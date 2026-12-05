"""
Generación de reportes consultables y exportables a CSV.
"""
import csv
import io
from datetime import datetime
from decimal import Decimal
from sqlalchemy import func, and_
from ..extensions import db
from ..models.venta import Venta, DetalleVenta
from ..models.producto import Producto
from ..models.inventario import MovimientoInventario


def reporte_ventas(fecha_inicio, fecha_fin):
    """
    Retorna dict con totales de ventas en el rango.
    fecha_inicio / fecha_fin: objetos date o datetime.
    """
    if isinstance(fecha_inicio, datetime):
        fi = fecha_inicio
    else:
        fi = datetime.combine(fecha_inicio, datetime.min.time())
    if isinstance(fecha_fin, datetime):
        ff = fecha_fin
    else:
        ff = datetime.combine(fecha_fin, datetime.max.time())

    ventas = Venta.query.filter(
        Venta.fecha_hora.between(fi, ff),
        Venta.estado == 'COMPLETADA'
    ).all()

    total_detal = sum(v.total for v in ventas if v.tipo_venta == 'DETAL') or Decimal('0')
    total_mayor = sum(v.total for v in ventas if v.tipo_venta == 'MAYOR') or Decimal('0')

    por_metodo = {}
    for v in ventas:
        por_metodo[v.metodo_pago] = por_metodo.get(v.metodo_pago, Decimal('0')) + v.total

    return {
        'ventas': ventas,
        'total_detal': total_detal,
        'total_mayor': total_mayor,
        'total_general': total_detal + total_mayor,
        'por_metodo': por_metodo,
        'cantidad': len(ventas),
    }


def productos_mas_vendidos(fecha_inicio, fecha_fin, limit=10):
    if isinstance(fecha_inicio, datetime):
        fi = fecha_inicio
    else:
        fi = datetime.combine(fecha_inicio, datetime.min.time())
    if isinstance(fecha_fin, datetime):
        ff = fecha_fin
    else:
        ff = datetime.combine(fecha_fin, datetime.max.time())

    resultados = db.session.query(
        Producto.nombre,
        func.sum(DetalleVenta.unidades_descontadas).label('total_unidades'),
        func.sum(DetalleVenta.subtotal).label('total_valor'),
    ).join(DetalleVenta, DetalleVenta.producto_id == Producto.id
    ).join(Venta, and_(
        Venta.id == DetalleVenta.venta_id,
        Venta.estado == 'COMPLETADA',
        Venta.fecha_hora.between(fi, ff)
    )).group_by(Producto.id
    ).order_by(func.sum(DetalleVenta.unidades_descontadas).desc()
    ).limit(limit).all()

    return resultados


def valor_inventario_actual():
    productos = Producto.query.filter_by(activo=True).all()
    items = [
        {
            'nombre': p.nombre,
            'stock': p.stock_base,
            'precio_detal': p.precio_detal,
            'valor': p.stock_base * p.precio_detal,
        }
        for p in productos
    ]
    total = sum(i['valor'] for i in items)
    return items, total


def reporte_mermas(fecha_inicio, fecha_fin):
    if isinstance(fecha_inicio, datetime):
        fi = fecha_inicio
    else:
        fi = datetime.combine(fecha_inicio, datetime.min.time())
    if isinstance(fecha_fin, datetime):
        ff = fecha_fin
    else:
        ff = datetime.combine(fecha_fin, datetime.max.time())

    movimientos = MovimientoInventario.query.filter(
        MovimientoInventario.tipo == 'MERMA',
        MovimientoInventario.fecha_hora.between(fi, ff)
    ).order_by(MovimientoInventario.fecha_hora.desc()).all()

    total_unidades = sum(abs(m.cantidad_unidades) for m in movimientos)
    return movimientos, total_unidades


def exportar_ventas_csv(fecha_inicio, fecha_fin):
    datos = reporte_ventas(fecha_inicio, fecha_fin)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Fecha', 'Tipo', 'Método Pago', 'Total', 'Estado'])
    for v in datos['ventas']:
        writer.writerow([
            v.id,
            v.fecha_hora.strftime('%Y-%m-%d %H:%M'),
            v.tipo_venta,
            v.metodo_pago,
            float(v.total),
            v.estado,
        ])
    return output.getvalue()


def exportar_inventario_csv():
    items, total = valor_inventario_actual()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Producto', 'Stock', 'Precio Detal', 'Valor Total'])
    for i in items:
        writer.writerow([i['nombre'], i['stock'], float(i['precio_detal']), float(i['valor'])])
    writer.writerow(['', '', 'TOTAL', float(total)])
    return output.getvalue()
