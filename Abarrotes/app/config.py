import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-clave-local-cambiar'

    # En Render: sqlite:////tmp/abarrotes.db  (vía variable de entorno)
    # En local:  sqlite:///instance/abarrotes.db  (por defecto)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, '..', 'instance', 'abarrotes.db')

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'connect_args': {
            'timeout': 30,
            'check_same_thread': False,
        }
    }

    BACKUP_DIR = os.environ.get('BACKUP_DIR') or \
        os.path.join(BASE_DIR, '..', 'backups')

    STOCK_ALERTA_DEFAULT = 10

    # En producción deshabilitar debug
    DEBUG = os.environ.get('FLASK_ENV') != 'production'
