from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from ..models.venta import Venta
from ..services.venta_service import confirmar_venta, anular_venta, METODOS_PAGO
from ..models.cliente import Cliente

ventas_bp = Blueprint('ventas', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@ventas_bp.route('/')
@login_required
def index():
    ventas = Venta.query.order_by(Venta.fecha_hora.desc()).limit(100).all()
    return render_template('ventas/index.html', ventas=ventas)


@ventas_bp.route('/pos')
@login_required
def pos():
    clientes = Cliente.query.filter_by(activo=True).order_by(Cliente.nombre).all()
    return render_template('ventas/pos.html', metodos_pago=METODOS_PAGO, clientes=clientes)


@ventas_bp.route('/confirmar', methods=['POST'])
@login_required
def confirmar():
    """Recibe JSON del POS y confirma la venta."""
    datos = request.get_json()
    if not datos:
        return jsonify({'error': 'Datos inválidos'}), 400

    items = datos.get('items', [])
    metodo_pago = datos.get('metodo_pago', 'EFECTIVO')
    cliente_id = datos.get('cliente_id') or None
    forzar_tipo = datos.get('forzar_tipo') or None

    try:
        venta = confirmar_venta(
            usuario_id=current_user.id,
            items=items,
            metodo_pago=metodo_pago,
            cliente_id=cliente_id,
            forzar_tipo=forzar_tipo,
        )
        return jsonify({
            'ok': True,
            'venta_id': venta.id,
            'total': float(venta.total),
        })
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Error interno al procesar la venta.'}), 500


@ventas_bp.route('/<int:vid>')
@login_required
def detalle(vid):
    venta = Venta.query.get_or_404(vid)
    return render_template('ventas/detalle.html', venta=venta)


@ventas_bp.route('/<int:vid>/anular', methods=['GET', 'POST'])
@login_required
@admin_required
def anular(vid):
    venta = Venta.query.get_or_404(vid)
    if request.method == 'POST':
        motivo = request.form.get('motivo', '').strip()
        try:
            anular_venta(vid, motivo, current_user.id)
            flash(f'Venta #{vid} anulada correctamente.', 'success')
            return redirect(url_for('ventas.detalle', vid=vid))
        except ValueError as e:
            flash(str(e), 'danger')
    return render_template('ventas/anular.html', venta=venta)
