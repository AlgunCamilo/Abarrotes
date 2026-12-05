"""
Lógica de negocio para productos y presentaciones.
"""
from ..extensions import db
from ..models.producto import Producto, PresentacionProducto, Categoria


def listar_productos(solo_activos=True):
    q = Producto.query
    if solo_activos:
        q = q.filter_by(activo=True)
    return q.order_by(Producto.nombre).all()


def obtener_producto(producto_id):
    return Producto.query.get_or_404(producto_id)


def crear_producto(datos):
    producto = Producto(
        nombre=datos['nombre'],
        id_categoria=datos['id_categoria'],
        unidad_base=datos['unidad_base'],
        precio_detal=datos['precio_detal'],
        precio_mayor=datos['precio_mayor'],
        cant_min_mayor=datos.get('cant_min_mayor', 0),
        stock_base=datos.get('stock_base', 0),
        stock_minimo=datos.get('stock_minimo', 10),
        activo=True,
    )
    db.session.add(producto)
    db.session.commit()
    return producto


def actualizar_producto(producto_id, datos):
    producto = obtener_producto(producto_id)
    for campo in ('nombre', 'id_categoria', 'unidad_base', 'precio_detal',
                  'precio_mayor', 'cant_min_mayor', 'stock_minimo'):
        if campo in datos:
            setattr(producto, campo, datos[campo])
    db.session.commit()
    return producto


def togglear_producto(producto_id):
    producto = obtener_producto(producto_id)
    producto.activo = not producto.activo
    db.session.commit()
    return producto


def crear_presentacion(producto_id, datos):
    pres = PresentacionProducto(
        producto_id=producto_id,
        nombre_presentacion=datos['nombre_presentacion'],
        factor_unidades=datos['factor_unidades'],
        precio_venta=datos['precio_venta'],
        es_mayorista=datos.get('es_mayorista', False),
        activo=True,
    )
    db.session.add(pres)
    db.session.commit()
    return pres


def actualizar_presentacion(pres_id, datos):
    pres = PresentacionProducto.query.get_or_404(pres_id)
    for campo in ('nombre_presentacion', 'factor_unidades', 'precio_venta', 'es_mayorista', 'activo'):
        if campo in datos:
            setattr(pres, campo, datos[campo])
    db.session.commit()
    return pres


def eliminar_presentacion(pres_id):
    pres = PresentacionProducto.query.get_or_404(pres_id)
    db.session.delete(pres)
    db.session.commit()
