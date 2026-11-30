from concurrent.futures import ThreadPoolExecutor

from matrilab.config import session_secret


def test_clave_de_sesion_persiste_entre_arranques(tmp_path):
    first=session_secret(tmp_path,{})
    assert len(first)>=32
    assert session_secret(tmp_path,{})==first


def test_clave_de_entorno_tiene_prioridad_sin_crear_archivo(tmp_path):
    secret='clave-de-prueba-con-longitud-suficiente-1234'
    assert session_secret(tmp_path,{'MATRILAB_SECRET':secret})==secret
    assert not list(tmp_path.iterdir())


def test_arranques_simultaneos_comparten_clave(tmp_path):
    with ThreadPoolExecutor(max_workers=4) as executor:
        values=list(executor.map(lambda _: session_secret(tmp_path,{}),range(4)))
    assert len(set(values))==1 and len(values[0])>=32
