import os
from flask import Flask
from sqlalchemy import event
from sqlalchemy.engine import Engine
from .extensions import db, login_manager
from .config import Config


# Habilitar PRAGMAs recomendados en cada conexión SQLite
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.close()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Crear directorios necesarios (funciona en local e en /tmp en Render)
    os.makedirs(app.instance_path, exist_ok=True)
    backup_dir = app.config.get('BACKUP_DIR', 'backups')
    os.makedirs(backup_dir, exist_ok=True)

    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Debes iniciar sesión para acceder.'
    login_manager.login_message_category = 'warning'

    # Registrar blueprints
    from .routes.auth import auth_bp
    from .routes.main import main_bp
    from .routes.productos import productos_bp
    from .routes.ventas import ventas_bp
    from .routes.inventario import inventario_bp
    from .routes.clientes import clientes_bp
    from .routes.caja import caja_bp
    from .routes.reportes import reportes_bp
    from .routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(productos_bp, url_prefix='/productos')
    app.register_blueprint(ventas_bp, url_prefix='/ventas')
    app.register_blueprint(inventario_bp, url_prefix='/inventario')
    app.register_blueprint(clientes_bp, url_prefix='/clientes')
    app.register_blueprint(caja_bp, url_prefix='/caja')
    app.register_blueprint(reportes_bp, url_prefix='/reportes')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # Crear tablas e inicializar datos
    with app.app_context():
        db.create_all()
        from .services.init_service import inicializar_datos
        inicializar_datos()

    return app
