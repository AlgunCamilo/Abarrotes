from flask import Blueprint, render_template
from flask_login import login_required
from ..services.inventario_service import listar_productos_stock_bajo
from ..services.caja_service import caja_hoy

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def dashboard():
    alertas = listar_productos_stock_bajo()
    caja = caja_hoy()
    return render_template('main/dashboard.html', alertas=alertas, caja=caja)
