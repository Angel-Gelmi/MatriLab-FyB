import pickle
from pathlib import Path
from types import SimpleNamespace

import pytest

from matrilab.domain import Agenda, CampoNombre, Horario
from matrilab.errors import CupoAgotado, CruceHorario, ErrorMatricula
from matrilab.agenda_archivo import ArchivoAgenda, SerializadorJSON, SerializadorPickle, main
from matrilab.db.repositories import RepositorioSQLite, RepositorioLectura, RepositorioEscritura
from tests.test_oop import sistema


def test_setter_conserva_valor_ante_error():
    campo = CampoNombre('  Ana  ')
    assert campo.valor == 'Ana'
    campo.valor = '  María  '
    assert campo.valor == 'María'
    for invalido in ('', '  ', 'x'*151, None):
        with pytest.raises(ValueError): campo.valor = invalido
        assert campo.valor == 'María'
    assert not hasattr(campo, '__valor')


def test_composicion_duck_typing_y_operadores():
    dato = SimpleNamespace(dia=1, inicio='08:00', fin='10:00')
    a = Agenda([dato])
    dato.inicio = '09:00'
    b = Agenda([Horario(2,'10:00','11:00')])
    suma = a + b
    assert len(suma) == 2 and len(a) == len(b) == 1
    assert str(suma) == 'Lunes 08:00–10:00 / Martes 10:00–11:00'
    assert repr(a) == "Agenda((Horario(dia=1, inicio='08:00', fin='10:00'),))"
    assert a == Agenda([Horario(1,'08:00','10:00')])
    assert a != b and a != []
    with pytest.raises(TypeError): a + []
    assert not a.se_cruza_con(Agenda([Horario(1,'10:00','12:00')]))
    assert a.se_cruza_con(Agenda([Horario(1,'09:00','11:00')]))


def test_mro_y_super_conservan_mensajes():
    assert RepositorioSQLite.__mro__[:3] == (RepositorioSQLite,RepositorioLectura,RepositorioEscritura)
    assert isinstance(CupoAgotado(), ErrorMatricula)
    assert str(CupoAgotado()) == 'El grupo ya no tiene vacantes.'
    assert str(CruceHorario('Química')) == 'Este horario se cruza con Química.'


@pytest.mark.parametrize('codec', [SerializadorJSON,SerializadorPickle])
def test_persistencia_objetos_y_no_sobrescritura(tmp_path,codec):
    agenda = Agenda([Horario(1,'08:00','10:00'),Horario(1,'08:00','10:00')])
    archivo = ArchivoAgenda(codec())
    ruta = tmp_path/'agenda'
    archivo.guardar(agenda,ruta)
    assert archivo.leer(ruta) == agenda
    assert archivo.leer(ruta) is not agenda
    with pytest.raises(FileExistsError): archivo.guardar(Agenda(),ruta)
    assert archivo.leer(ruta) == agenda


@pytest.mark.parametrize('contenido', [b'not pickle', pickle.dumps(eval), pickle.dumps({'version':1,'bloques':[[8,'08:00','10:00']]}), pickle.dumps({'version':1,'bloques':[]})+b'extra'])
def test_pickle_rechaza_referencias_y_contenido_invalido(tmp_path,contenido):
    ruta = tmp_path/'invalido.pkl'
    ruta.write_bytes(contenido)
    with pytest.raises(ValueError): ArchivoAgenda(SerializadorPickle()).leer(ruta)


def test_contrato_json_no_reconstruye_horarios_invalidos(tmp_path):
    ruta = tmp_path/'agenda.json'
    ruta.write_text('{"version":1,"bloques":[[1,"11:00","08:00"]]}')
    with pytest.raises(ValueError): ArchivoAgenda(SerializadorJSON()).leer(ruta)


def test_finally_revierte_si_commit_falla():
    class ConexionFallida:
        in_transaction = False
        def execute(self,sql): self.in_transaction = True
        def commit(self): raise RuntimeError('fallo al confirmar')
        def rollback(self): self.in_transaction = False
    conexion = ConexionFallida()
    with pytest.raises(RuntimeError):
        with RepositorioSQLite(conexion).transaccion(): pass
    assert not conexion.in_transaction


@pytest.mark.parametrize('formato', ['json','pickle'])
def test_utilidad_exporta_base_sin_modificarla(sistema,tmp_path,capsys,formato):
    conn, _ = sistema
    base = conn.execute('PRAGMA database_list').fetchone()[2]
    original = Path(base).read_bytes()
    ruta = tmp_path/('export.'+formato)
    main(['exportar',str(ruta),'--base',base,'--formato',formato])
    main(['leer',str(ruta),'--formato',formato])
    assert '4 bloques' in capsys.readouterr().out
    assert Path(base).read_bytes() == original
