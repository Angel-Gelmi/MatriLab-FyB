from datetime import timedelta
from contextlib import closing
import sqlite3

import pytest
import app as mod
from matrilab.services import periods
from matrilab.services.backups import purge, recover_accounts


@pytest.fixture
def database(tmp_path):
    path=tmp_path/'db.sqlite'
    mod.app.config.update(TESTING=True,DATABASE=str(path),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db()
        conn=mod.db()
        conn.execute("INSERT INTO users(code,name,password,role) VALUES('001','Ana','preserved-hash','student')")
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G','D','L','A',1,'08:00','10:00','Presencial',1,1)")
        conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,1,'confirmed',?)",(mod.stamp(mod.now()),))
        yield conn,path,tmp_path/'copies'


def test_transition_backup_expiry_and_isolated_recovery(database,tmp_path):
    conn,path,copies=database
    instant=mod.now()
    backup=periods.transition(conn,path,copies,'2026-I','2026-II',instant)
    assert conn.execute('SELECT password FROM users').fetchone()[0]=='preserved-hash'
    assert conn.execute('SELECT count(*) FROM selections').fetchone()[0]==0
    assert conn.execute('SELECT enroll_start FROM settings').fetchone()[0] is None
    with closing(sqlite3.connect(backup)) as original:
        assert original.execute('SELECT count(*) FROM selections').fetchone()[0]==1
    destination=tmp_path/'recovery'/'accounts.sqlite'
    recover_accounts(backup,destination,instant)
    with closing(sqlite3.connect(destination)) as recovered:
        assert recovered.execute('SELECT count(*) FROM users').fetchone()[0]==1
        assert recovered.execute('SELECT count(*) FROM selections').fetchone()[0]==0
        assert recovered.execute('SELECT count(*) FROM options').fetchone()[0]==0
    assert purge(copies,instant+timedelta(days=7,seconds=-1))==0
    assert purge(copies,instant+timedelta(days=7))==1
    assert not backup.exists()


def test_failed_backup_aborts_transition(database,monkeypatch):
    conn,path,copies=database
    def fail(*args): raise OSError('Disco no disponible')
    monkeypatch.setattr(periods,'snapshot',fail)
    with pytest.raises(OSError): periods.transition(conn,path,copies,'2026-I','2026-II',mod.now())
    assert conn.execute('SELECT count(*) FROM selections').fetchone()[0]==1
    assert conn.execute('SELECT period FROM settings').fetchone()[0]=='2026-I'
    assert not conn.in_transaction


def test_failed_deletion_rolls_back_and_keeps_copy(database):
    conn,path,copies=database
    conn.execute("CREATE TRIGGER fail_delete BEFORE DELETE ON options BEGIN SELECT RAISE(ABORT,'simulated'); END")
    with pytest.raises(sqlite3.IntegrityError): periods.transition(conn,path,copies,'2026-I','2026-II',mod.now())
    assert conn.execute('SELECT count(*) FROM selections').fetchone()[0]==1
    assert len(list(copies.glob('*.sqlite')))==1


def test_student_cannot_transition(database):
    client=mod.app.test_client()
    with client.session_transaction() as session: session.update(user_id=1,csrf='test')
    assert client.post('/admin/semestre',data={'csrf':'test','confirm':'si','period':'2026-II','expected':'2026-I'}).status_code==403
