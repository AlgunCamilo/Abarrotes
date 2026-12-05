from ..extensions import db


class Cliente(db.Model):
    __tablename__ = 'clientes'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    telefono = db.Column(db.String(30))
    identificacion = db.Column(db.String(30))
    notas = db.Column(db.Text)
    saldo_pendiente = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    ventas = db.relationship('Venta', backref='cliente', lazy=True)

    def __repr__(self):
        return f'<Cliente {self.nombre}>'
