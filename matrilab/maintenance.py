"""Mantenimiento independiente de las solicitudes, ligado al proceso web."""
import logging
from threading import Event, Thread


def maintenance_loop(action, stop, interval=30):
    while not stop.is_set():
        try:
            action()
        except Exception:
            logging.getLogger(__name__).exception('Falló el mantenimiento; se reintentará.')
        stop.wait(interval)


def start_maintenance(action, interval=30):
    stop=Event()
    thread=Thread(target=maintenance_loop,args=(action,stop,interval),name='matrilab-maintenance',daemon=True)
    thread.start()
    return stop,thread
