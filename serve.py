"""Servidor WSGI local con mantenimiento periódico (también en Windows)."""
import os
from waitress import serve
from app import app, init_db, maintenance_once
from matrilab.maintenance import start_maintenance


def main():
    with app.app_context():
        init_db()
    stop,worker=start_maintenance(maintenance_once)
    try:
        serve(app,host=os.environ.get('MATRILAB_HOST','127.0.0.1'),
              port=int(os.environ.get('MATRILAB_PORT','5000')),threads=8)
    finally:
        stop.set(); worker.join(timeout=35)


if __name__=='__main__':
    main()
