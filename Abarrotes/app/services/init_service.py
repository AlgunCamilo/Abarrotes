"""
Inicialización idempotente de datos base: categorías, unidades y usuario admin.
"""
from ..extensions import db
from ..models.producto import Categoria
from ..models.usuario import Usuario


CATEGORIAS_INICIALES = [
    'Huevos',
    'Lácteos',
    'Panela y endulzantes',
    'Granos y cereales',
    'Aceites',
    'Enlatados',
    'Bebidas',
    'Otros',
]


def inicializar_datos():
    # Categorías
    for nombre in CATEGORIAS_INICIALES:
        if not Categoria.query.filter_by(nombre=nombre).first():
            db.session.add(Categoria(nombre=nombre))

    # Usuario administrador inicial (solo si no existe ninguno)
    if not Usuario.query.filter_by(rol='admin').first():
        admin = Usuario(
            nombre='Administrador',
            username='admin',
            rol='admin',
            activo=True,
        )
        admin.set_password('admin1234')
        db.session.add(admin)

    db.session.commit()
