from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from ..extensions import db
from ..models.cliente import Cliente

clientes_bp = Blueprint('clientes', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@clientes_bp.route('/')
@login_required
def index():
    clientes = Cliente.query.order_by(Cliente.nombre).all()
    return render_template('clientes/index.html', clientes=clientes)


@clientes_bp.route('/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo():
    if request.method == 'POST':
        cliente = Cliente(
            nombre=request.form['nombre'],
            telefono=request.form.get('telefono'),
            identificacion=request.form.get('identificacion'),
            notas=request.form.get('notas'),
        )
        db.session.add(cliente)
        db.session.commit()
        flash(f'Cliente "{cliente.nombre}" registrado.', 'success')
        return redirect(url_for('clientes.index'))
    return render_template('clientes/form.html', cliente=None)


@clientes_bp.route('/<int:cid>')
@login_required
def detalle(cid):
    cliente = Cliente.query.get_or_404(cid)
    return render_template('clientes/detalle.html', cliente=cliente)


@clientes_bp.route('/<int:cid>/editar', methods=['GET', 'POST'])
@login_required
def editar(cid):
    cliente = Cliente.query.get_or_404(cid)
    if request.method == 'POST':
        cliente.nombre = request.form['nombre']
        cliente.telefono = request.form.get('telefono')
        cliente.identificacion = request.form.get('identificacion')
        cliente.notas = request.form.get('notas')
        db.session.commit()
        flash('Cliente actualizado.', 'success')
        return redirect(url_for('clientes.detalle', cid=cid))
    return render_template('clientes/form.html', cliente=cliente)


@clientes_bp.route('/<int:cid>/abono', methods=['POST'])
@login_required
def abono(cid):
    cliente = Cliente.query.get_or_404(cid)
    monto = float(request.form.get('monto', 0))
    if monto <= 0:
        flash('El monto del abono debe ser mayor a cero.', 'danger')
    else:
        from decimal import Decimal
        cliente.saldo_pendiente = max(
            Decimal('0'),
            (cliente.saldo_pendiente or Decimal('0')) - Decimal(str(monto))
        )
        db.session.commit()
        flash(f'Abono de ${monto:,.0f} registrado. Saldo pendiente: ${float(cliente.saldo_pendiente):,.0f}', 'success')
    return redirect(url_for('clientes.detalle', cid=cid))
