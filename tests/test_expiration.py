from datetime import timedelta

import pytest
import sqlite3

import app as mod


def test_limpieza_revierte_todo_si_falla_la_actualizacion(tmp_path):
    mod.app.config.update(TESTING=True, DATABASE=str(tmp_path / 'temporal.sqlite'), SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db()
        db=mod.db()
        instant=mod.stamp(mod.now())
        expired=mod.stamp(mod.now()-timedelta(hours=1))
        db.execute("INSERT INTO users(code,name,password,role) VALUES('1','Alumno','hash','student')")
        db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G','D','L','A',1,'08:00','10:00','Presencial',1,1)")
        db.execute("INSERT INTO carts(user_id,period,expires,status) VALUES(1,'2026-I',?,'open')",(expired,))
        db.execute("INSERT INTO selections(user_id,option_id,cart_id,status,created) VALUES(1,1,1,'reserved',?)",(instant,))
        db.execute("CREATE TRIGGER fail_expiration BEFORE UPDATE ON carts BEGIN SELECT RAISE(ABORT,'error simulado'); END")
        with pytest.raises(sqlite3.IntegrityError):
            mod.expiration()
        assert db.execute('SELECT status FROM selections').fetchone()[0]=='reserved'
        assert db.execute('SELECT status FROM carts').fetchone()[0]=='open'
        assert not db.in_transaction


def test_comando_libera_reserva_sin_peticion_de_estudiante(tmp_path):
    mod.app.config.update(TESTING=True, DATABASE=str(tmp_path / 'temporal.sqlite'), SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        db.execute("INSERT INTO users(code,name,password,role) VALUES('1','Alumno','hash','student')")
        db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G','D','L','A',1,'08:00','10:00','Presencial',1,1)")
        db.execute("INSERT INTO carts(user_id,period,expires,status) VALUES(1,'2026-I',?,'open')",(mod.stamp(mod.now()-timedelta(seconds=1)),))
        db.execute("INSERT INTO selections(user_id,option_id,cart_id,status,created) VALUES(1,1,1,'reserved',?)",(mod.stamp(mod.now()),))
    result=mod.app.test_cli_runner().invoke(args=['expire-reservations'])
    assert result.exit_code == 0, result.output
    with mod.app.app_context():
        assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='expired'
        assert mod.db().execute('SELECT status FROM carts').fetchone()[0]=='expired'
