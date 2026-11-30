from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import app as mod


def test_simultaneous_group_changes_preserve_losing_students_seat(tmp_path):
    mod.app.config.update(TESTING=True, DATABASE=str(tmp_path/'changes.sqlite'), SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); conn=mod.db(); instant=mod.now()
        conn.execute('UPDATE settings SET change_start=?,change_end=?', (mod.stamp(instant-timedelta(hours=1)), mod.stamp(instant+timedelta(hours=1))))
        for uid in (1, 2):
            conn.execute("INSERT INTO users(code,name,password,role) VALUES(?,'Alumno','unused','student')", (str(uid),))
        for group in ('Origen', 'Destino'):
            conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,?,'D','L','A',1,'08:00','10:00','Presencial',?,1)", (group, 2 if group=='Origen' else 1))
        for uid in (1, 2):
            conn.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(?,1,'confirmed',?)", (uid, mod.stamp(instant)))
    def change(uid):
        client=mod.app.test_client()
        with client.session_transaction() as session: session.update(user_id=uid,csrf='test')
        return client.post(f'/cambiar/{uid}/2',data={'csrf':'test','confirm':'si'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(change, (1,2))) == [302,302]
    with mod.app.app_context():
        rows=mod.db().execute("SELECT user_id,option_id FROM selections WHERE status='confirmed'").fetchall()
        assert sorted(r['option_id'] for r in rows)==[1,2]
        assert {r['user_id'] for r in rows}=={1,2}
        assert mod.db().execute("SELECT count(*) FROM selections WHERE status='changed'").fetchone()[0]==1


def test_cincuenta_estudiantes_compiten_por_diez_vacantes(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'concurrency.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); conn=mod.db(); instant=mod.now()
        conn.execute('UPDATE settings SET enroll_start=?,enroll_end=?',(mod.stamp(instant-timedelta(hours=1)),mod.stamp(instant+timedelta(hours=4))))
        conn.executemany("INSERT INTO users(code,name,password,role) VALUES(?,?,'unused','student')",[(str(i),f'Estudiante {i}') for i in range(1,51)])
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G','D','L','A',1,'08:00','10:00','Presencial',10,1)")
    def reserve(uid):
        client=mod.app.test_client()
        with client.session_transaction() as session: session.update(user_id=uid,csrf='test')
        return client.post('/agregar/1',data={'csrf':'test'}).status_code
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert set(pool.map(reserve,range(1,51)))=={302}
    with mod.app.app_context():
        rows=mod.db().execute("SELECT user_id FROM selections WHERE status='reserved'").fetchall()
        assert len(rows)==10
        assert len({row[0] for row in rows})==10
        owners=[row[0] for row in rows]
    def confirm(uid):
        client=mod.app.test_client()
        with client.session_transaction() as session: session.update(user_id=uid,csrf='test')
        return client.post('/confirmar',data={'csrf':'test'}).status_code
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert set(pool.map(confirm,owners+owners))=={302}
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM selections WHERE status='confirmed'").fetchone()[0]==10
        assert mod.db().execute("SELECT count(*) FROM carts WHERE status='open'").fetchone()[0]==0
