from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import pytest
from matrilab.db.connection import connect
from matrilab.db.runtime import initialize


@pytest.mark.parametrize('problem', ['duplicate_course', 'overcapacity', 'orphan_reservation'])
def test_migration_rejects_ambiguous_enrollments_and_preserves_source(tmp_path, problem):
    path = tmp_path / 'old.sqlite'
    conn = connect(path)
    conn.executescript(Path('matrilab/db/runtime_schema.sql').read_text(encoding='utf-8'))
    conn.executemany("INSERT INTO users(code,name,password,role) VALUES(?,'Ana','hash','student')", [('01',), ('02',)])
    for group in ('G1', 'G2'):
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,?,'D','L','A',1,'08:00','10:00','Presencial',1,1)", (group,))
    conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,1,'confirmed','2026-01-01')")
    if problem == 'duplicate_course':
        conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,2,'confirmed','2026-01-01')")
    elif problem == 'overcapacity':
        conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,'confirmed','2026-01-01')")
    else:
        conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,2,'reserved','2026-01-01')")
    with pytest.raises(ValueError, match='requiere'):
        initialize(conn, path, datetime.now(timezone.utc))
    assert conn.execute('SELECT count(*) FROM selections').fetchone()[0] == 2
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='runtime_versions'").fetchone()
    assert len(list((tmp_path/'protected-backups').glob('*.sqlite'))) == 1
    conn.close()


def test_migra_base_publicada_sin_perder_matriculas(tmp_path):
    path=tmp_path/'old.sqlite'
    conn=connect(path)
    script=Path('matrilab/db/runtime_schema.sql').read_text(encoding='utf-8')
    conn.executescript(script)
    conn.execute("INSERT INTO users(code,name,password,role) VALUES('01','Ana','hash','student')")
    conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G','D','L','A',1,'08:00','10:00','Presencial',1,1)")
    conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,1,'confirmed','2026-01-01')")
    initialize(conn,path,datetime.now(timezone.utc))
    assert conn.execute('SELECT status FROM selections').fetchone()[0]=='confirmed'
    assert conn.execute('SELECT password FROM users').fetchone()[0]=='hash'
    assert conn.execute('SELECT version FROM runtime_versions').fetchone()[0]==1
    assert len(list((tmp_path/'protected-backups').glob('*.sqlite')))==1
    initialize(conn,path,datetime.now(timezone.utc))
    assert len(list((tmp_path/'protected-backups').glob('*.sqlite')))==1
    conn.close()


def test_migracion_rechaza_carritos_duplicados_sin_borrar_datos(tmp_path):
    path=tmp_path/'old.sqlite'
    conn=connect(path)
    conn.executescript(Path('matrilab/db/runtime_schema.sql').read_text(encoding='utf-8'))
    conn.execute("INSERT INTO users(code,name,password,role) VALUES('01','Ana','hash','student')")
    for _ in range(2): conn.execute("INSERT INTO carts(user_id,period,expires,status) VALUES(1,'2026-I','2026-12-01','open')")
    with pytest.raises(sqlite3.IntegrityError): initialize(conn,path,datetime.now(timezone.utc))
    assert conn.execute('SELECT count(*) FROM carts').fetchone()[0]==2
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='runtime_versions'").fetchone()
    conn.close()
