"""
Lógica de negocio central para registro y anulación de ventas.
Toda la operación de confirmar/anular se ejecuta en una transacción atómica.
"""
from datetime import datetime
from decimal import Decimal
from ..extensions import db
from ..models.producto import Producto, PresentacionProducto
from ..models.venta import Venta, DetalleVenta
from ..models.inventario import MovimientoInventario
from ..models.caja import CajaDiaria


METODOS_PAGO = ['EFECTIVO', 'NEQUI', 'DAVIPLATA', 'TRANSFERENCIA', 'FIADO']


def calcular_precio(producto, presentacion, cantidad_presentacion, forzar_tipo=None):
    """
    Determina el precio unitario a aplicar (por presentación o por unidad base).
    Retorna (precio_unitario, tipo_venta).
    """
    # Si la presentación es estrictamente mayorista, siempre precio mayor
    if presentacion and presentacion.es_mayorista:
        return Decimal(str(presentacion.precio_venta)), 'MAYOR'

    # Si hay presentación con precio propio, usarlo; si no, precio base del producto
    if presentacion:
        precio_base = Decimal(str(presentacion.precio_venta))
        unidades_totales = cantidad_presentacion * presentacion.factor_unidades
    else:
        precio_base = Decimal(str(producto.precio_detal))
        unidades_totales = cantidad_presentacion

    # Evaluar umbral de mayoreo
    if forzar_tipo == 'MAYOR':
        tipo = 'MAYOR'
    elif forzar_tipo == 'DETAL':
        tipo = 'DETAL'
    elif producto.cant_min_mayor > 0 and unidades_totales >= producto.cant_min_mayor:
        tipo = 'MAYOR'
    else:
        tipo = 'DETAL'

    if tipo == 'MAYOR' and not presentacion:
        return Decimal(str(producto.precio_mayor)), tipo

    return precio_base, tipo


def validar_stock(producto_id, unidades_requeridas):
    """
    Retorna True si hay stock suficiente, lanza ValueError si no.
    """
    producto = Producto.query.get(producto_id)
    if not producto:
        raise ValueError('Producto no encontrado.')
    if producto.stock_base < unidades_requeridas:
        raise ValueError(
            f'Stock insuficiente para "{producto.nombre}". '
            f'Disponible: {producto.stock_base} unidades. '
            f'Requerido: {unidades_requeridas}.'
        )
    return True


def confirmar_venta(usuario_id, items, metodo_pago, cliente_id=None, forzar_tipo=None):
    """
    items: lista de dicts con claves:
        producto_id, presentacion_id (opcional), cantidad_presentacion, forzar_tipo (opcional por ítem)

    Ejecuta todo en una transacción atómica:
        1. Verifica stock
        2. Inserta Venta y DetalleVenta
        3. Descuenta stock_base
        4. Registra MovimientoInventario tipo VENTA
        5. Actualiza CajaDiaria si está abierta
    """
    if metodo_pago not in METODOS_PAGO:
        raise ValueError(f'Método de pago inválido: {metodo_pago}')

    if not items:
        raise ValueError('La venta debe tener al menos un ítem.')

    try:
        total_venta = Decimal('0')
        tipo_venta_global = 'DETAL'
        lineas = []

        for item in items:
            producto = Producto.query.with_for_update().get(item['producto_id'])
            if not producto or not producto.activo:
                raise ValueError(f'Producto #{item["producto_id"]} no disponible.')

            presentacion = None
            if item.get('presentacion_id'):
                presentacion = PresentacionProducto.query.get(item['presentacion_id'])

            cant_pres = int(item['cantidad_presentacion'])
            factor = presentacion.factor_unidades if presentacion else 1
            unidades = cant_pres * factor

            tipo_item = item.get('forzar_tipo') or forzar_tipo
            precio_unit, tipo = calcular_precio(producto, presentacion, cant_pres, tipo_item)

            # Verificar stock (re-lectura con lock)
            if producto.stock_base < unidades:
                raise ValueError(
                    f'Stock insuficiente para "{producto.nombre}". '
                    f'Disponible: {producto.stock_base}, requerido: {unidades}.'
                )

            subtotal = precio_unit * cant_pres
            total_venta += subtotal

            if tipo == 'MAYOR':
                tipo_venta_global = 'MAYOR'

            lineas.append({
                'producto': producto,
                'presentacion_id': item.get('presentacion_id'),
                'cantidad_presentacion': cant_pres,
                'unidades_descontadas': unidades,
                'precio_unitario': precio_unit,
                'subtotal': subtotal,
                'tipo': tipo,
            })

        # Insertar cabecera de venta
        venta = Venta(
            usuario_id=usuario_id,
            cliente_id=cliente_id,
            tipo_venta=tipo_venta_global,
            metodo_pago=metodo_pago,
            total=total_venta,
            estado='COMPLETADA',
        )
        db.session.add(venta)
        db.session.flush()  # obtener venta.id antes del commit

        for linea in lineas:
            detalle = DetalleVenta(
                venta_id=venta.id,
                producto_id=linea['producto'].id,
                presentacion_id=linea['presentacion_id'],
                cantidad_presentacion=linea['cantidad_presentacion'],
                unidades_descontadas=linea['unidades_descontadas'],
                precio_unitario=linea['precio_unitario'],
                subtotal=linea['subtotal'],
            )
            db.session.add(detalle)

            # Descontar stock
            linea['producto'].stock_base -= linea['unidades_descontadas']

            # Movimiento inventario
            mov = MovimientoInventario(
                producto_id=linea['producto'].id,
                tipo='VENTA',
                cantidad_unidades=-linea['unidades_descontadas'],
                motivo=f'Venta #{venta.id}',
                usuario_id=usuario_id,
                venta_id=venta.id,
            )
            db.session.add(mov)

        # Actualizar caja diaria si hay una abierta hoy
        hoy = datetime.utcnow().date()
        caja = CajaDiaria.query.filter_by(fecha=hoy, estado='ABIERTA').first()
        if caja:
            campo_pago = {
                'EFECTIVO': 'total_efectivo',
                'NEQUI': 'total_nequi',
                'DAVIPLATA': 'total_daviplata',
                'TRANSFERENCIA': 'total_transferencia',
                'FIADO': 'total_fiado',
            }.get(metodo_pago)
            if campo_pago:
                current = getattr(caja, campo_pago) or Decimal('0')
                setattr(caja, campo_pago, current + total_venta)

        db.session.commit()
        return venta

    except Exception:
        db.session.rollback()
        raise


def anular_venta(venta_id, motivo, usuario_id):
    """
    Anula una venta: cambia estado, restaura stock y registra movimiento ANULACION.
    Solo un administrador debería poder ejecutar esto (verificar en la ruta).
    """
    if not motivo or not motivo.strip():
        raise ValueError('El motivo de anulación es obligatorio.')

    try:
        venta = Venta.query.with_for_update().get(venta_id)
        if not venta:
            raise ValueError('Venta no encontrada.')
        if venta.estado == 'ANULADA':
            raise ValueError('La venta ya fue anulada.')

        venta.estado = 'ANULADA'
        venta.motivo_anulacion = motivo.strip()
        venta.anulada_en = datetime.utcnow()
        venta.anulada_por_id = usuario_id

        for detalle in venta.detalles:
            producto = Producto.query.with_for_update().get(detalle.producto_id)
            if producto:
                producto.stock_base += detalle.unidades_descontadas

            mov = MovimientoInventario(
                producto_id=detalle.producto_id,
                tipo='ANULACION',
                cantidad_unidades=detalle.unidades_descontadas,
                motivo=f'Anulación venta #{venta_id}: {motivo}',
                usuario_id=usuario_id,
                venta_id=venta_id,
            )
            db.session.add(mov)

        # Revertir en caja diaria
        hoy = datetime.utcnow().date()
        caja = CajaDiaria.query.filter_by(fecha=hoy, estado='ABIERTA').first()
        if caja:
            campo_pago = {
                'EFECTIVO': 'total_efectivo',
                'NEQUI': 'total_nequi',
                'DAVIPLATA': 'total_daviplata',
                'TRANSFERENCIA': 'total_transferencia',
                'FIADO': 'total_fiado',
            }.get(venta.metodo_pago)
            if campo_pago:
                current = getattr(caja, campo_pago) or Decimal('0')
                nuevo = current - venta.total
                setattr(caja, campo_pago, max(nuevo, Decimal('0')))

        db.session.commit()
        return venta

    except Exception:
        db.session.rollback()
        raise
