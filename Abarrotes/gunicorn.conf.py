# Configuración de Gunicorn para Render
import os

# En Render el puerto llega por variable de entorno
port = os.environ.get("PORT", "10000")
bind = f"0.0.0.0:{port}"

# 1 worker es suficiente para demo con SQLite
workers = 1
threads = 2
timeout = 120
accesslog = "-"
errorlog = "-"
loglevel = "info"
