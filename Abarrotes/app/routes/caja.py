from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from ..services.caja_service import (
    caja_hoy, abrir_caja, cerrar_caja, registrar_egreso, historial_cajas
)

caja_bp = Blueprint('caja', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@caja_bp.route('/')
@login_required
def index():
    caja = caja_hoy()
    return render_template('caja/index.html', caja=caja)


@caja_bp.route('/abrir', methods=['POST'])
@login_required
@admin_required
def abrir():
    base = request.form.get('base_inicial', '0')
    try:
        abrir_caja(float(base), current_user.id)
        flash('Caja abierta correctamente.', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    return redirect(url_for('caja.index'))


@caja_bp.route('/<int:cid>/cerrar', methods=['POST'])
@login_required
@admin_required
def cerrar(cid):
    arqueo = request.form.get('arqueo_contado', '0')
    obs = request.form.get('observaciones', '')
    try:
        cerrar_caja(cid, float(arqueo), obs, current_user.id)
        flash('Caja cerrada. Arqueo guardado.', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    return redirect(url_for('caja.index'))


@caja_bp.route('/<int:cid>/egreso', methods=['POST'])
@login_required
def egreso(cid):
    descripcion = request.form.get('descripcion', '').strip()
    monto = request.form.get('monto', '0')
    try:
        registrar_egreso(cid, descripcion, float(monto), current_user.id)
        flash('Egreso registrado.', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    return redirect(url_for('caja.index'))


@caja_bp.route('/historial')
@login_required
@admin_required
def historial():
    cajas = historial_cajas()
    return render_template('caja/historial.html', cajas=cajas)
