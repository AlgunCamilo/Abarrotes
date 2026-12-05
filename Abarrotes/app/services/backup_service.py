"""
Copia de seguridad del archivo SQLite.
"""
import os
import shutil
from datetime import datetime
from flask import current_app


def hacer_backup():
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
    # Extraer ruta del archivo .db desde la URI sqlite:///...
    if db_uri.startswith('sqlite:///'):
        db_path = db_uri[len('sqlite:///'):]
    else:
        raise ValueError('Solo se soporta backup de SQLite.')

    # Si la ruta es relativa, anclarla al directorio de la app
    if not os.path.isabs(db_path):
        db_path = os.path.join(current_app.root_path, '..', db_path)

    db_path = os.path.normpath(db_path)

    if not os.path.exists(db_path):
        raise FileNotFoundError(f'Archivo de base de datos no encontrado: {db_path}')

    backup_dir = current_app.config.get('BACKUP_DIR', 'backups')
    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    destino = os.path.join(backup_dir, f'abarrotes_{timestamp}.db')

    shutil.copy2(db_path, destino)
    return destino
