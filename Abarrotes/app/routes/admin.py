from flask import Blueprint, render_template, redirect, url_for, flash, request, Response
from flask_login import login_required, current_user
from ..extensions import db
from ..models.usuario import Usuario
from ..models.producto import Categoria
from ..services.backup_service import hacer_backup

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.es_admin:
            flash('Acción restringida al administrador.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@admin_required
def index():
    usuarios = Usuario.query.order_by(Usuario.nombre).all()
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    return render_template('admin/index.html', usuarios=usuarios, categorias=categorias)


# --- Usuarios ---

@admin_bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
@admin_required
def nuevo_usuario():
    if request.method == 'POST':
        username = request.form['username'].strip()
        if Usuario.query.filter_by(username=username).first():
            flash('El nombre de usuario ya existe.', 'danger')
        else:
            u = Usuario(
                nombre=request.form['nombre'],
                username=username,
                rol=request.form.get('rol', 'cajero'),
                activo=True,
            )
            u.set_password(request.form['password'])
            db.session.add(u)
            db.session.commit()
            flash(f'Usuario "{u.nombre}" creado.', 'success')
            return redirect(url_for('admin.index'))
    return render_template('admin/usuario_form.html', usuario=None)


@admin_bp.route('/usuarios/<int:uid>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_usuario(uid):
    usuario = Usuario.query.get_or_404(uid)
    if request.method == 'POST':
        usuario.nombre = request.form['nombre']
        usuario.rol = request.form.get('rol', 'cajero')
        usuario.activo = bool(request.form.get('activo'))
        nueva_pass = request.form.get('password', '').strip()
        if nueva_pass:
            usuario.set_password(nueva_pass)
        db.session.commit()
        flash('Usuario actualizado.', 'success')
        return redirect(url_for('admin.index'))
    return render_template('admin/usuario_form.html', usuario=usuario)


# --- Categorías ---

@admin_bp.route('/categorias/nueva', methods=['POST'])
@login_required
@admin_required
def nueva_categoria():
    nombre = request.form.get('nombre', '').strip()
    if nombre:
        if not Categoria.query.filter_by(nombre=nombre).first():
            db.session.add(Categoria(nombre=nombre))
            db.session.commit()
            flash(f'Categoría "{nombre}" creada.', 'success')
        else:
            flash('La categoría ya existe.', 'warning')
    return redirect(url_for('admin.index'))


# --- Respaldo ---

@admin_bp.route('/backup', methods=['POST'])
@login_required
@admin_required
def backup():
    try:
        destino = hacer_backup()
        flash(f'Respaldo guardado en: {destino}', 'success')
    except Exception as e:
        flash(f'Error al hacer respaldo: {e}', 'danger')
    return redirect(url_for('admin.index'))
