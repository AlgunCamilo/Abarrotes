from datetime import datetime
from ..extensions import db


class MovimientoInventario(db.Model):
    __tablename__ = 'movimientos_inventario'

    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)
    tipo = db.Column(db.String(15), nullable=False)
    # ENTRADA, VENTA, MERMA, AJUSTE, ANULACION
    cantidad_unidades = db.Column(db.Integer, nullable=False)  # positivo=entrada, negativo=salida
    motivo = db.Column(db.String(255))
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=True)
    venta_id = db.Column(db.Integer, db.ForeignKey('ventas.id'), nullable=True)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    usuario = db.relationship('Usuario', lazy=True)

    def __repr__(self):
        return f'<Movimiento {self.tipo} prod={self.producto_id} cant={self.cantidad_unidades}>'
