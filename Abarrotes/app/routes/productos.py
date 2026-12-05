from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from ..models.producto import Categoria, Producto, PresentacionProducto
from ..services.producto_service import (
    listar_productos, crear_producto, actualizar_producto,
    togglear_producto, crear_presentacion, actualizar_presentacion, eliminar_presentacion
)

productos_bp = Blueprint('productos', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@productos_bp.route('/')
@login_required
def index():
    productos = listar_productos(solo_activos=False)
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    return render_template('productos/index.html', productos=productos, categorias=categorias)


@productos_bp.route('/nuevo', methods=['GET', 'POST'])
@login_required
@admin_required
def nuevo():
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    if request.method == 'POST':
        try:
            datos = {
                'nombre': request.form['nombre'],
                'id_categoria': int(request.form['id_categoria']),
                'unidad_base': request.form['unidad_base'],
                'precio_detal': request.form['precio_detal'],
                'precio_mayor': request.form['precio_mayor'],
                'cant_min_mayor': int(request.form.get('cant_min_mayor') or 0),
                'stock_base': int(request.form.get('stock_base') or 0),
                'stock_minimo': int(request.form.get('stock_minimo') or 10),
            }
            producto = crear_producto(datos)
            flash(f'Producto "{producto.nombre}" creado.', 'success')
            return redirect(url_for('productos.detalle', pid=producto.id))
        except Exception as e:
            flash(f'Error al crear producto: {e}', 'danger')
    return render_template('productos/form.html', categorias=categorias, producto=None)


@productos_bp.route('/<int:pid>')
@login_required
def detalle(pid):
    producto = Producto.query.get_or_404(pid)
    return render_template('productos/detalle.html', producto=producto)


@productos_bp.route('/<int:pid>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar(pid):
    producto = Producto.query.get_or_404(pid)
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    if request.method == 'POST':
        try:
            datos = {
                'nombre': request.form['nombre'],
                'id_categoria': int(request.form['id_categoria']),
                'unidad_base': request.form['unidad_base'],
                'precio_detal': request.form['precio_detal'],
                'precio_mayor': request.form['precio_mayor'],
                'cant_min_mayor': int(request.form.get('cant_min_mayor') or 0),
                'stock_minimo': int(request.form.get('stock_minimo') or 10),
            }
            actualizar_producto(pid, datos)
            flash('Producto actualizado.', 'success')
            return redirect(url_for('productos.detalle', pid=pid))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    return render_template('productos/form.html', categorias=categorias, producto=producto)


@productos_bp.route('/<int:pid>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle(pid):
    p = togglear_producto(pid)
    estado = 'activado' if p.activo else 'desactivado'
    flash(f'Producto "{p.nombre}" {estado}.', 'info')
    return redirect(url_for('productos.index'))


# --- Presentaciones ---

@productos_bp.route('/<int:pid>/presentaciones/nueva', methods=['GET', 'POST'])
@login_required
@admin_required
def nueva_presentacion(pid):
    producto = Producto.query.get_or_404(pid)
    if request.method == 'POST':
        try:
            datos = {
                'nombre_presentacion': request.form['nombre_presentacion'],
                'factor_unidades': int(request.form['factor_unidades']),
                'precio_venta': request.form['precio_venta'],
                'es_mayorista': bool(request.form.get('es_mayorista')),
            }
            crear_presentacion(pid, datos)
            flash('Presentación creada.', 'success')
        except Exception as e:
            flash(f'Error: {e}', 'danger')
    return redirect(url_for('productos.detalle', pid=pid))


@productos_bp.route('/presentaciones/<int:pres_id>/editar', methods=['POST'])
@login_required
@admin_required
def editar_presentacion(pres_id):
    pres = PresentacionProducto.query.get_or_404(pres_id)
    try:
        datos = {
            'nombre_presentacion': request.form['nombre_presentacion'],
            'factor_unidades': int(request.form['factor_unidades']),
            'precio_venta': request.form['precio_venta'],
            'es_mayorista': bool(request.form.get('es_mayorista')),
            'activo': bool(request.form.get('activo')),
        }
        actualizar_presentacion(pres_id, datos)
        flash('Presentación actualizada.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    return redirect(url_for('productos.detalle', pid=pres.producto_id))


@productos_bp.route('/presentaciones/<int:pres_id>/eliminar', methods=['POST'])
@login_required
@admin_required
def eliminar_presentacion_view(pres_id):
    pres = PresentacionProducto.query.get_or_404(pres_id)
    pid = pres.producto_id
    try:
        eliminar_presentacion(pres_id)
        flash('Presentación eliminada.', 'info')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    return redirect(url_for('productos.detalle', pid=pid))


# --- API JSON para el POS ---

@productos_bp.route('/api/buscar')
@login_required
def api_buscar():
    q = request.args.get('q', '')
    productos = Producto.query.filter(
        Producto.activo == True,
        Producto.nombre.ilike(f'%{q}%')
    ).limit(20).all()

    resultado = []
    for p in productos:
        resultado.append({
            'id': p.id,
            'nombre': p.nombre,
            'unidad_base': p.unidad_base,
            'stock_base': p.stock_base,
            'precio_detal': float(p.precio_detal),
            'precio_mayor': float(p.precio_mayor),
            'cant_min_mayor': p.cant_min_mayor,
            'presentaciones': [
                {
                    'id': pr.id,
                    'nombre': pr.nombre_presentacion,
                    'factor': pr.factor_unidades,
                    'precio': float(pr.precio_venta),
                    'es_mayorista': pr.es_mayorista,
                }
                for pr in p.presentaciones if pr.activo
            ],
        })
    return jsonify(resultado)
