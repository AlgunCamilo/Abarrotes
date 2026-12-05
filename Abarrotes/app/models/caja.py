from datetime import datetime
from ..extensions import db


class CajaDiaria(db.Model):
    __tablename__ = 'caja_diaria'

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False, unique=True)
    usuario_apertura_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    base_inicial = db.Column(db.Numeric(14, 2), default=0, nullable=False)
    abierta_en = db.Column(db.DateTime, default=datetime.utcnow)
    cerrada_en = db.Column(db.DateTime)
    usuario_cierre_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=True)
    total_efectivo = db.Column(db.Numeric(14, 2), default=0)
    total_nequi = db.Column(db.Numeric(14, 2), default=0)
    total_daviplata = db.Column(db.Numeric(14, 2), default=0)
    total_transferencia = db.Column(db.Numeric(14, 2), default=0)
    total_fiado = db.Column(db.Numeric(14, 2), default=0)
    total_egresos = db.Column(db.Numeric(14, 2), default=0)
    arqueo_contado = db.Column(db.Numeric(14, 2))
    observaciones = db.Column(db.Text)
    estado = db.Column(db.String(10), default='ABIERTA')  # ABIERTA / CERRADA

    egresos = db.relationship('EgresoCaja', backref='caja', lazy=True)

    @property
    def total_ventas(self):
        return (
            (self.total_efectivo or 0) +
            (self.total_nequi or 0) +
            (self.total_daviplata or 0) +
            (self.total_transferencia or 0) +
            (self.total_fiado or 0)
        )

    @property
    def arqueo_esperado(self):
        return (self.base_inicial or 0) + (self.total_efectivo or 0) - (self.total_egresos or 0)

    def __repr__(self):
        return f'<CajaDiaria {self.fecha} {self.estado}>'


class EgresoCaja(db.Model):
    __tablename__ = 'egresos_caja'

    id = db.Column(db.Integer, primary_key=True)
    caja_id = db.Column(db.Integer, db.ForeignKey('caja_diaria.id'), nullable=False)
    descripcion = db.Column(db.String(255), nullable=False)
    monto = db.Column(db.Numeric(14, 2), nullable=False)
    registrado_en = db.Column(db.DateTime, default=datetime.utcnow)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)

    def __repr__(self):
        return f'<EgresoCaja ${self.monto} - {self.descripcion}>'
