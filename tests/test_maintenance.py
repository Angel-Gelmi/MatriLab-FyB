from threading import Event
from matrilab.maintenance import maintenance_loop, start_maintenance


def test_mantenimiento_reintenta_tras_fallo_y_sin_solicitudes():
    stop=Event()
    calls=[]
    def action():
        calls.append(1)
        if len(calls)==1: raise OSError('Fallo temporal')
        stop.set()
    maintenance_loop(action,stop,interval=0)
    assert len(calls)==2


def test_reinicio_ejecuta_limpieza_inmediatamente():
    for _ in range(2):
        called=Event()
        stop,thread=start_maintenance(called.set,interval=30)
        assert called.wait(2)
        stop.set(); thread.join(2)
        assert not thread.is_alive()
