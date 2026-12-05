from datetime import datetime
from ..extensions import db


class Venta(db.Model):
    __tablename__ = 'ventas'

    id = db.Column(db.Integer, primary_key=True)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=True)
    tipo_venta = db.Column(db.String(10), nullable=False, default='DETAL')  # DETAL / MAYOR
    metodo_pago = db.Column(db.String(30), nullable=False, default='EFECTIVO')
    # EFECTIVO, NEQUI, DAVIPLATA, TRANSFERENCIA, FIADO
    total = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    estado = db.Column(db.String(15), nullable=False, default='COMPLETADA')
    # COMPLETADA / ANULADA
    motivo_anulacion = db.Column(db.String(255))
    anulada_en = db.Column(db.DateTime)
    anulada_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=True)

    detalles = db.relationship('DetalleVenta', backref='venta',
                               lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Venta #{self.id} {self.estado}>'


class DetalleVenta(db.Model):
    __tablename__ = 'detalle_ventas'

    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey('ventas.id'), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)
    presentacion_id = db.Column(db.Integer, db.ForeignKey('presentaciones_producto.id'), nullable=True)
    cantidad_presentacion = db.Column(db.Integer, nullable=False, default=1)
    unidades_descontadas = db.Column(db.Integer, nullable=False, default=1)
    precio_unitario = db.Column(db.Numeric(12, 2), nullable=False)   # precio congelado
    subtotal = db.Column(db.Numeric(14, 2), nullable=False)

    producto = db.relationship('Producto', lazy=True)
    presentacion = db.relationship('PresentacionProducto', lazy=True)

    def __repr__(self):
        return f'<DetalleVenta venta={self.venta_id} prod={self.producto_id}>'
