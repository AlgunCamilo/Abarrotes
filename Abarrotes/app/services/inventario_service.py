"""
Lógica de negocio para entradas de mercancía, mermas y ajustes de inventario.
Todas las operaciones críticas se ejecutan en transacciones atómicas.
"""
from sqlalchemy import text
from ..extensions import db
from ..models.producto import Producto, PresentacionProducto
from ..models.inventario import MovimientoInventario


def _pragma_sqlite(connection):
    connection.execute(text('PRAGMA foreign_keys = ON'))
    connection.execute(text('PRAGMA journal_mode = WAL'))


def registrar_entrada(producto_id, cantidad_unidades, motivo, usuario_id,
                      presentacion_id=None):
    """
    Suma stock al producto. Si se indica presentacion_id, multiplica por factor_unidades.
    """
    with db.engine.connect() as conn:
        _pragma_sqlite(conn)

    producto = Producto.query.get_or_404(producto_id)

    if presentacion_id:
        pres = PresentacionProducto.query.get_or_404(presentacion_id)
        total_unidades = cantidad_unidades * pres.factor_unidades
    else:
        total_unidades = cantidad_unidades

    try:
        producto.stock_base += total_unidades
        mov = MovimientoInventario(
            producto_id=producto_id,
            tipo='ENTRADA',
            cantidad_unidades=total_unidades,
            motivo=motivo or 'Entrada de mercancía',
            usuario_id=usuario_id,
        )
        db.session.add(mov)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return total_unidades


def registrar_merma(producto_id, cantidad_unidades, motivo, usuario_id):
    """
    Descuenta stock como pérdida/merma sin afectar caja.
    """
    if not motivo or not motivo.strip():
        raise ValueError('El motivo es obligatorio para registrar una merma.')

    producto = Producto.query.get_or_404(producto_id)

    if producto.stock_base < cantidad_unidades:
        raise ValueError(
            f'Stock insuficiente. Stock actual: {producto.stock_base} unidades.'
        )

    try:
        producto.stock_base -= cantidad_unidades
        mov = MovimientoInventario(
            producto_id=producto_id,
            tipo='MERMA',
            cantidad_unidades=-cantidad_unidades,
            motivo=motivo.strip(),
            usuario_id=usuario_id,
        )
        db.session.add(mov)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def registrar_ajuste(producto_id, nuevo_stock, motivo, usuario_id):
    """
    Ajusta el stock a un valor absoluto (ej. después de un conteo físico).
    """
    if not motivo or not motivo.strip():
        raise ValueError('El motivo es obligatorio para un ajuste de inventario.')

    producto = Producto.query.get_or_404(producto_id)
    diferencia = nuevo_stock - producto.stock_base

    try:
        producto.stock_base = nuevo_stock
        mov = MovimientoInventario(
            producto_id=producto_id,
            tipo='AJUSTE',
            cantidad_unidades=diferencia,
            motivo=motivo.strip(),
            usuario_id=usuario_id,
        )
        db.session.add(mov)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def listar_movimientos(producto_id=None, tipo=None, limit=200):
    q = MovimientoInventario.query
    if producto_id:
        q = q.filter_by(producto_id=producto_id)
    if tipo:
        q = q.filter_by(tipo=tipo)
    return q.order_by(MovimientoInventario.fecha_hora.desc()).limit(limit).all()


def listar_productos_stock_bajo():
    return Producto.query.filter(
        Producto.activo == True,
        Producto.stock_base <= Producto.stock_minimo
    ).all()
