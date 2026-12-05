"""
Lógica de negocio para apertura, cierre de caja y egresos.
"""
from datetime import datetime, date
from decimal import Decimal
from ..extensions import db
from ..models.caja import CajaDiaria, EgresoCaja


def caja_hoy():
    return CajaDiaria.query.filter_by(fecha=date.today()).first()


def abrir_caja(base_inicial, usuario_id):
    hoy = date.today()
    existente = CajaDiaria.query.filter_by(fecha=hoy).first()
    if existente:
        raise ValueError('Ya existe una caja para hoy.')

    caja = CajaDiaria(
        fecha=hoy,
        usuario_apertura_id=usuario_id,
        base_inicial=Decimal(str(base_inicial)),
        estado='ABIERTA',
    )
    db.session.add(caja)
    db.session.commit()
    return caja


def cerrar_caja(caja_id, arqueo_contado, observaciones, usuario_id):
    caja = CajaDiaria.query.get_or_404(caja_id)
    if caja.estado == 'CERRADA':
        raise ValueError('La caja ya está cerrada.')

    caja.cerrada_en = datetime.utcnow()
    caja.usuario_cierre_id = usuario_id
    caja.arqueo_contado = Decimal(str(arqueo_contado))
    caja.observaciones = observaciones
    caja.estado = 'CERRADA'
    db.session.commit()
    return caja


def registrar_egreso(caja_id, descripcion, monto, usuario_id):
    caja = CajaDiaria.query.get_or_404(caja_id)
    if caja.estado != 'ABIERTA':
        raise ValueError('No se puede registrar un egreso en una caja cerrada.')

    egreso = EgresoCaja(
        caja_id=caja_id,
        descripcion=descripcion,
        monto=Decimal(str(monto)),
        usuario_id=usuario_id,
    )
    caja.total_egresos = (caja.total_egresos or Decimal('0')) + Decimal(str(monto))
    db.session.add(egreso)
    db.session.commit()
    return egreso


def historial_cajas(limit=30):
    return CajaDiaria.query.order_by(CajaDiaria.fecha.desc()).limit(limit).all()
