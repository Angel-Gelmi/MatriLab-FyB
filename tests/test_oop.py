"""Contratos POO y fallos transaccionales sin contexto Flask ni datos reales."""
from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from matrilab.db.connection import connect
from matrilab.db.repositories import RepositorioLectura, RepositorioEscritura, RepositorioSQLite
from matrilab.db.runtime import initialize
from matrilab.domain import Usuario, Estudiante, Administrador, Horario, Carrito, Seleccion, Reserva, Matricula
from matrilab.errors import CupoAgotado, CursoDuplicado, CruceHorario
from matrilab.imports.workflows import ImportadorExcel, ImportadorHorarios, ImportadorEstudiantes, importador_para
from matrilab.services.enrollment import ServicioMatricula


@pytest.fixture
def sistema(tmp_path):
    path = tmp_path/'poo.sqlite'
    conn = connect(path)
    instant = datetime(2026, 11, 30, 14, tzinfo=timezone.utc)
    initialize(conn, str(path), instant)
    conn.execute('UPDATE settings SET enroll_start=?,enroll_end=?,change_start=?,change_end=?', ((instant-timedelta(hours=1)).isoformat(), (instant+timedelta(hours=5)).isoformat(), (instant-timedelta(hours=1)).isoformat(), (instant+timedelta(hours=5)).isoformat()))
    conn.execute("INSERT INTO users(code,name,password,role) VALUES('TEST','Prueba','unused','student')")
    for code, group, day in [('C1','A',1),('C1','B',2),('C2','A',1),('C3','A',3)]:
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I',?,'Curso',0,?,'','Lab','Aula',?,'08:00','10:00','Presencial',1,1)", (code,group,day))
    yield conn, instant
    conn.close()


def test_contratos_abstractos_y_roles():
    for clase in (Usuario, Seleccion, RepositorioLectura, RepositorioEscritura, ImportadorExcel):
        with pytest.raises(TypeError):
            clase()
    for usuario, rol in [(Estudiante(1,'E'),'student'), (Administrador(2,'A'),'admin')]:
        assert usuario.permite(rol)
        assert usuario.permite(None)
        assert not usuario.permite('admin' if rol=='student' else 'student')
        assert Usuario.desde_registro(dict(id=usuario.id,name=usuario.nombre,role=rol)) == usuario
    assert issubclass(RepositorioSQLite, RepositorioLectura)
    assert issubclass(RepositorioSQLite, RepositorioEscritura)


def test_retiro_polimorfico_segun_estado():
    reserva = Reserva(1,1,1)
    matricula = Matricula(1,1,1)
    assert reserva.permite_retiro(True,False)
    assert not matricula.permite_retiro(True,False)
    assert not reserva.permite_retiro(False,True)
    assert matricula.permite_retiro(False,True)
    assert Seleccion.desde_registro(dict(id=1,user_id=1,option_id=1,status='expired')) is None


def test_horarios_contiguos_y_carrito():
    assert not Horario(1,'08:00','10:00').se_cruza_con(Horario(1,'10:00','12:00'))
    assert Horario(1,'08:00','10:00').se_cruza_con(Horario(1,'09:00','11:00'))
    now = datetime(2026,11,30,tzinfo=timezone.utc)
    assert Carrito.nuevo(1,'2026-I',now,(now+timedelta(hours=5)).isoformat()).vencimiento == (now+timedelta(hours=3)).isoformat()
    assert Carrito.nuevo(1,'2026-I',now,(now+timedelta(hours=1)).isoformat()).vencimiento == (now+timedelta(hours=1)).isoformat()


def test_servicio_funciona_sin_flask_y_emite_errores_especificos(sistema):
    conn, instant = sistema
    service = ServicioMatricula(RepositorioSQLite(conn),1,lambda:instant)
    service.agregar(1)
    with pytest.raises(CupoAgotado): service.agregar(1)
    with pytest.raises(CursoDuplicado): service.agregar(2)
    with pytest.raises(CruceHorario): service.agregar(3)
    service.agregar(4)
    assert service.confirmar().mensaje == 'Matrícula confirmada.'
    assert [r['status'] for r in service.seleccion()] == ['confirmed','confirmed']


def test_fallo_despues_de_liberar_origen_revierte_cambio(sistema):
    conn, instant = sistema
    service = ServicioMatricula(RepositorioSQLite(conn),1,lambda:instant)
    service.agregar(1); service.confirmar()
    conn.execute("CREATE TRIGGER fallo_cambio BEFORE INSERT ON selections WHEN NEW.option_id=2 BEGIN SELECT RAISE(ABORT,'fallo simulado'); END")
    with pytest.raises(sqlite3.IntegrityError): service.cambiar(1,2,True)
    assert [(r['id'],r['status']) for r in service.seleccion()] == [(1,'confirmed')]
    assert not conn.in_transaction


def test_fallo_confirmacion_revierte_todas_las_selecciones(sistema):
    conn, instant = sistema
    service = ServicioMatricula(RepositorioSQLite(conn),1,lambda:instant)
    service.agregar(1); service.agregar(4)
    conn.execute("CREATE TRIGGER fallo_carrito BEFORE UPDATE ON carts WHEN NEW.status='confirmed' BEGIN SELECT RAISE(ABORT,'fallo simulado'); END")
    with pytest.raises(sqlite3.IntegrityError): service.confirmar()
    assert [r['status'] for r in service.seleccion()] == ['reserved','reserved']
    assert conn.execute('SELECT status FROM carts').fetchone()[0]=='open'
    assert not conn.in_transaction


def test_importadores_comparten_contrato():
    for tipo, clase, destino in [('students',ImportadorEstudiantes,'usuarios'),('schedule',ImportadorHorarios,'oferta')]:
        importer = importador_para(tipo)
        assert isinstance(importer, ImportadorExcel)
        assert isinstance(importer, clase)
        assert importer.destino == destino
    with pytest.raises(ValueError): importador_para('otro')
