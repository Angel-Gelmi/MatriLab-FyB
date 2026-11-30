"""Entrada para alojamiento WSGI; no inicia servidores ni hilos auxiliares.

La plataforma debe configurar MATRILAB_DB y MATRILAB_HTTPS antes de importar.
El mantenimiento independiente requiere un proceso externo (ver DEPLOYMENT.md).
"""
from app import app as application, init_db

with application.app_context():
    init_db()
