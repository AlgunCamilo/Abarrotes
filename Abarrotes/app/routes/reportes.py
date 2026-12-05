from datetime import date, timedelta
from flask import Blueprint, render_template, request, Response
from flask_login import login_required
from ..services.reporte_service import (
    reporte_ventas, productos_mas_vendidos, valor_inventario_actual,
    reporte_mermas, exportar_ventas_csv, exportar_inventario_csv
)

reportes_bp = Blueprint('reportes', __name__)


def _parse_fechas():
    hoy = date.today()
    fi_str = request.args.get('fecha_inicio', (hoy - timedelta(days=30)).isoformat())
    ff_str = request.args.get('fecha_fin', hoy.isoformat())
    try:
        fi = date.fromisoformat(fi_str)
        ff = date.fromisoformat(ff_str)
    except ValueError:
        fi = hoy - timedelta(days=30)
        ff = hoy
    return fi, ff


@reportes_bp.route('/')
@login_required
def index():
    fi, ff = _parse_fechas()
    ventas_data = reporte_ventas(fi, ff)
    top_productos = productos_mas_vendidos(fi, ff)
    mermas, total_mermas = reporte_mermas(fi, ff)
    inventario, valor_total = valor_inventario_actual()

    return render_template(
        'reportes/index.html',
        fi=fi, ff=ff,
        ventas_data=ventas_data,
        top_productos=top_productos,
        mermas=mermas,
        total_mermas=total_mermas,
        inventario=inventario,
        valor_total=valor_total,
    )


@reportes_bp.route('/ventas.csv')
@login_required
def exportar_ventas():
    fi, ff = _parse_fechas()
    csv_data = exportar_ventas_csv(fi, ff)
    nombre = f'ventas_{fi}_{ff}.csv'
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{nombre}"'}
    )


@reportes_bp.route('/inventario.csv')
@login_required
def exportar_inventario():
    csv_data = exportar_inventario_csv()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="inventario.csv"'}
    )
