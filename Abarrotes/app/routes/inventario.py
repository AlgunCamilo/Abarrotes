from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from ..models.producto import Producto
from ..services.inventario_service import (
    registrar_entrada, registrar_merma, registrar_ajuste,
    listar_movimientos, listar_productos_stock_bajo
)

inventario_bp = Blueprint('inventario', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@inventario_bp.route('/')
@login_required
def index():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    alertas = listar_productos_stock_bajo()
    return render_template('inventario/index.html', productos=productos, alertas=alertas)


@inventario_bp.route('/entrada', methods=['GET', 'POST'])
@login_required
@admin_required
def entrada():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    if request.method == 'POST':
        try:
            pid = int(request.form['producto_id'])
            cantidad = int(request.form['cantidad'])
            motivo = request.form.get('motivo', 'Entrada de mercancía')
            pres_id = request.form.get('presentacion_id') or None
            if pres_id:
                pres_id = int(pres_id)
            total = registrar_entrada(pid, cantidad, motivo, current_user.id, pres_id)
            flash(f'Entrada registrada: {total} unidades añadidas al inventario.', 'success')
            return redirect(url_for('inventario.index'))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    return render_template('inventario/entrada.html', productos=productos)


@inventario_bp.route('/merma', methods=['GET', 'POST'])
@login_required
def merma():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    if request.method == 'POST':
        try:
            pid = int(request.form['producto_id'])
            cantidad = int(request.form['cantidad'])
            motivo = request.form.get('motivo', '').strip()
            registrar_merma(pid, cantidad, motivo, current_user.id)
            flash('Merma registrada correctamente.', 'success')
            return redirect(url_for('inventario.index'))
        except ValueError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    return render_template('inventario/merma.html', productos=productos)


@inventario_bp.route('/ajuste', methods=['GET', 'POST'])
@login_required
@admin_required
def ajuste():
    productos = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
    if request.method == 'POST':
        try:
            pid = int(request.form['producto_id'])
            nuevo_stock = int(request.form['nuevo_stock'])
            motivo = request.form.get('motivo', '').strip()
            registrar_ajuste(pid, nuevo_stock, motivo, current_user.id)
            flash('Ajuste de inventario registrado.', 'success')
            return redirect(url_for('inventario.index'))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    return render_template('inventario/ajuste.html', productos=productos)


@inventario_bp.route('/movimientos')
@login_required
def movimientos():
    pid = request.args.get('producto_id', type=int)
    tipo = request.args.get('tipo')
    movs = listar_movimientos(producto_id=pid, tipo=tipo)
    productos = Producto.query.order_by(Producto.nombre).all()
    return render_template('inventario/movimientos.html', movimientos=movs,
                           productos=productos, pid=pid, tipo_filtro=tipo)
