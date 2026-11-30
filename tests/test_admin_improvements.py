from datetime import timedelta
from io import BytesIO
import pytest
from openpyxl import Workbook
import app as mod


@pytest.fixture
def admin(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'admin.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); c=mod.db()
        c.execute("INSERT INTO users VALUES(1,'ADM','Admin','hash','admin'),(2,'0001','Anterior','password-preserved','student'),(3,'ADM2','Otro','hash','admin')")
        c.execute("INSERT INTO student_profiles VALUES(2,'Anterior','Ana','00123')")
        for code,day in [('C1',1),('C2',2)]:
            c.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published,raw) VALUES('2026-I',?,'Curso',0,'','Por asignar','Lab','A',?,'08:00','10:00','Presencial',15,0,'Texto original')",(code,day))
    client=mod.app.test_client()
    with client.session_transaction() as s: s.update(user_id=1,csrf='test')
    return client


def students_file():
    book=Workbook();s=book.active
    s.append(['apellidos','nombres','codigo_universitario','celular'])
    s.append(['Nuevo','Ana','0001','00999'])
    s.append(['Rojas','Luis','0002','00888'])
    s.append(['Admin','Invalido','ADM','00777'])
    out=BytesIO();book.save(out);book.close();out.seek(0);return out


def schedule_file():
    book=Workbook();s=book.active;s['A1']='Laboratorio 1 Aula A 2026-I'
    s['B3']='Lunes';s['A4']='08:00 - 10:00';s['B4']='FB100';s['C4']='Curso nuevo'
    out=BytesIO();book.save(out);book.close();out.seek(0);return out


def preview(client,kind='schedule'):
    route='/admin/importar' if kind=='schedule' else '/admin/estudiantes/importar'
    response=client.post(route,data={'csrf':'test','file':(schedule_file() if kind=='schedule' else students_file(),'datos.xlsx')})
    assert '/admin/importaciones/' in response.location
    return response.location


def test_reemplazo_confirmado_cancelacion_y_revision_obsoleta(admin):
    url=preview(admin)
    assert '2 borradores por reemplazar' in admin.get(url).get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==2
    admin.post(url,data={'csrf':'test','action':'cancel'})
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==2
    url=preview(admin)
    with mod.app.app_context(): mod.db().execute("UPDATE options SET course='Cambio posterior' WHERE id=1")
    response=admin.post(url,data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'Los datos cambiaron' in response.get_data(as_text=True)
    url=preview(admin)
    admin.post(url,data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==1
        assert mod.db().execute('SELECT code FROM options').fetchone()[0]=='FB100'
    response=admin.post(url,data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'revisión venció' in response.get_data(as_text=True)


def test_revision_privada_expira_y_publicacion_bloquea(admin,monkeypatch):
    url=preview(admin)
    with admin.session_transaction() as s:s['user_id']=3
    assert 'revisión venció' in admin.get(url,follow_redirects=True).get_data(as_text=True)
    with admin.session_transaction() as s:s['user_id']=1
    instant=mod.now();monkeypatch.setattr(mod,'now',lambda:instant+timedelta(hours=3))
    assert 'revisión venció' in admin.post(url,data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    monkeypatch.setattr(mod,'now',lambda:instant)
    url=preview(admin)
    with mod.app.app_context():mod.db().execute("INSERT INTO published_offers VALUES('2026-I','2026-01-01')")
    assert 'bloqueada' in admin.post(url,data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context():assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==2


def test_actualiza_estudiante_sin_perder_password_ni_matricula(admin):
    with mod.app.app_context():
        mod.db().execute("UPDATE options SET published=1 WHERE id=1")
        mod.db().execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,'confirmed','2026-01-01')")
    url=preview(admin,'students');page=admin.get(url).get_data(as_text=True)
    assert 'Anterior' in page and 'Nuevo' in page and 'Administración' in page
    with mod.app.app_context():assert mod.db().execute('SELECT phone FROM student_profiles WHERE user_id=2').fetchone()[0]=='00123'
    admin.post(url,data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        c=mod.db()
        assert c.execute('SELECT phone FROM student_profiles WHERE user_id=2').fetchone()[0]=='00999'
        assert c.execute('SELECT password FROM users WHERE id=2').fetchone()[0]=='password-preserved'
        assert c.execute('SELECT status FROM selections').fetchone()[0]=='confirmed'
        assert c.execute('SELECT name FROM users WHERE id=1').fetchone()[0]=='Admin'
        assert c.execute("SELECT 1 FROM users WHERE code='0002'").fetchone()


def test_aforo_obligatorio_virtual_exento_y_confirmacion(admin):
    page=admin.get('/admin/publicacion').get_data(as_text=True)
    assert 'falta confirmar el aforo' in page and 'Corregir horario #1' in page
    assert 'action="/admin/publicar"' not in page
    admin.post('/admin/aforo',data={'csrf':'test','lab':'Lab','room':'A','capacity':'15'})
    with mod.app.app_context():mod.db().execute("UPDATE options SET mode='Virtual',lab='',room='' WHERE id=2")
    page=admin.get('/admin/publicacion?paso=publicar').get_data(as_text=True)
    assert '30 en total' in page and 'action="/admin/publicar"' in page
    admin.post('/admin/publicar',data={'csrf':'test'})
    with mod.app.app_context():assert mod.db().execute('SELECT sum(published) FROM options').fetchone()[0]==0
    response=admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    assert 'paso=programar' in response.location


def test_corrige_horas_conserva_original_y_rechaza_cruce(admin):
    data=dict(csrf='test',period='2026-I',code='C1',course='Curso',teacher='',lab='Lab',room='A',day='1',mode='Presencial',start='07:00',end='09:00')
    admin.post('/admin/opcion/1',data=data)
    with mod.app.app_context():
        row=mod.db().execute('SELECT * FROM options WHERE id=1').fetchone()
        assert row['start']=='07:00' and '08:00–10:00' in row['raw'] and 'Texto original' in row['raw']
    data['day']='2'
    assert 'Conflicto' in admin.post('/admin/opcion/1',data=data,follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context():assert mod.db().execute('SELECT day FROM options WHERE id=1').fetchone()[0]==1


def test_fechas_sin_superposicion_y_limite_contiguo(admin):
    data=dict(csrf='test',period='2026-I',enroll_start='2026-12-01T08:00',enroll_end='2026-12-02T08:00',change_start='2026-12-02T07:00',change_end='2026-12-03T08:00')
    assert 'sin superposición' in admin.post('/admin/fechas',data=data,follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context():assert mod.db().execute('SELECT enroll_start FROM settings').fetchone()[0] is None
    data['change_start']=data['enroll_end'];admin.post('/admin/fechas',data=data)
    with mod.app.app_context():
        row=mod.db().execute('SELECT * FROM settings').fetchone()
        assert row['enroll_end']==row['change_start'] and '13:00' in row['enroll_end']


def test_prioridad_de_problemas_y_limpieza_de_revisiones(admin):
    from matrilab.services.admin_views import build_view
    from matrilab.services.expiration import expire
    url=preview(admin,'students')
    with mod.app.app_context():
        c=mod.db();c.execute("UPDATE options SET mode='Virtual',course='A completo' WHERE id=1")
        c.execute("UPDATE options SET course='Z pendiente' WHERE id=2")
        assert [o['id'] for o in build_view(c,'2026-I',{})['options']]==[2,1]
        assert [o['id'] for o in build_view(c,'2026-I',{'sort':'course'})['options']]==[1,2]
        expire(c,mod.stamp(mod.now()+timedelta(hours=3)),None)
        assert c.execute('SELECT count(*) FROM import_reviews').fetchone()[0]==0


def test_migracion_version_uno_conserva_cuentas_y_es_idempotente(admin):
    with mod.app.app_context():
        c=mod.db();c.execute('DROP TABLE import_reviews');c.execute('DROP TABLE student_contacts');c.execute('DELETE FROM runtime_versions WHERE version>=2')
        mod.init_db()
        assert c.execute('SELECT max(version) FROM runtime_versions').fetchone()[0]==3
        assert c.execute('SELECT password FROM users WHERE id=2').fetchone()[0]=='password-preserved'
        assert c.execute('SELECT count(*) FROM options').fetchone()[0]==2
        from pathlib import Path
        directory=Path(mod.app.config['DATABASE']).parent/'protected-backups'
        assert len(list(directory.glob('*.sqlite')))==1
        mod.init_db()
        assert len(list(directory.glob('*.sqlite')))==1
