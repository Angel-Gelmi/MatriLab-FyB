from datetime import timedelta
import sqlite3
import pytest
from werkzeug.security import generate_password_hash
import app as mod
from importer import leer_excel

@pytest.fixture
def env(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'test.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); d=mod.db(); n=mod.now()
        d.execute("UPDATE settings SET enroll_start=?,enroll_end=?,change_start=?,change_end=? WHERE id=1",(mod.stamp(n-timedelta(hours=1)),mod.stamp(n+timedelta(hours=5)),mod.stamp(n-timedelta(hours=1)),mod.stamp(n+timedelta(hours=5))))
        for code in ('A','B'):
            d.execute("INSERT INTO users(code,name,password,role) VALUES(?,?,?,'student')",(code,code,generate_password_hash('password')))
        for code,course,day,start in [('C1','Química',1,'08:00'),('C1','Química',2,'08:00'),('C2','Biología',1,'08:30')]:
            d.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I',?,?,200,'G1','Docente','Lab','Aula',?,?,?,'Presencial',1,1)",(code,course,day,start,'10:00'))
    c=mod.app.test_client()
    def signin(uid=1):
        with c.session_transaction() as s: s.update(user_id=uid,role='student',name='Alumno',csrf='test')
    signin(); return c,signin

def post(c,path): return c.post(path,data={'csrf':'test'},follow_redirects=True)

def test_reserva_confirmacion_y_cupo(env):
    c,signin=env
    assert post(c,'/agregar/1').status_code == 200
    signin(2)
    assert 'ya no tiene vacantes' in post(c,'/agregar/1').get_data(as_text=True)
    signin(1)
    assert 'Matrícula confirmada' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='confirmed'

def test_cruce_y_cambio_atomico(env):
    c,_=env; post(c,'/agregar/1')
    assert 'se cruza' in post(c,'/agregar/3').get_data(as_text=True)
    post(c,'/confirmar')
    assert 'Cambio confirmado' in post(c,'/cambiar/1/2').get_data(as_text=True)
    with mod.app.app_context(): assert [x[0] for x in mod.db().execute('SELECT status FROM selections ORDER BY id')]==['changed','confirmed']

def test_vencimiento_libera(env):
    c,_=env; post(c,'/agregar/1')
    with mod.app.app_context(): mod.db().execute('UPDATE carts SET expires=?',(mod.stamp(mod.now()-timedelta(seconds=1)),))
    assert 'No hay reservas vigentes' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='expired'

def test_lectura_excel_real():
    from pathlib import Path
    p=Path(r'C:\Users\HP\Downloads\Horario_laboratorios.xlsx')
    if not p.exists(): pytest.skip('Ejemplo local no disponible')
    rows=leer_excel(p)
    assert len(rows)>50
    assert any(x['modalidad']=='Virtual' for x in rows)
    assert any(x['codigo']=='IS-386' and x['inicio']=='07:00' and x['fin']=='09:00' for x in rows)

def test_cierre_expira_reservas(env):
    c,_=env; post(c,'/agregar/1')
    with mod.app.app_context(): mod.db().execute('UPDATE settings SET enroll_end=?',(mod.stamp(mod.now()-timedelta(seconds=1)),))
    assert 'No hay reservas vigentes' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='expired'

def test_usuarios_compiten_por_ultima_vacante(env):
    from concurrent.futures import ThreadPoolExecutor
    def reserve(uid):
        c=mod.app.test_client()
        with c.session_transaction() as s: s.update(user_id=uid,role='student',name='Alumno',csrf='test')
        return post(c,'/agregar/1').status_code
    with ThreadPoolExecutor(max_workers=2) as pool: assert list(pool.map(reserve,[1,2])) == [200,200]
    with mod.app.app_context(): assert mod.db().execute("SELECT count(*) FROM selections WHERE status='reserved'").fetchone()[0]==1

def test_horario_se_muestra_en_pagina_y_no_en_titulo(env):
    c,_=env
    post(c,'/agregar/1')
    html=c.get('/estudiante').get_data(as_text=True)
    assert '<title>Mis laboratorios · Farmacia y Bioquímica</title>' in html
    assert 'Mi horario semanal' in html and 'Química' in html
    assert 'días correspondientes' in html

def test_conflicto_ofrece_alternativa_disponible(env):
    c,_=env
    post(c,'/agregar/3')
    html=c.get('/estudiante').get_data(as_text=True)
    assert 'Este horario se cruza con Biología' in html
    assert 'Alternativas disponibles' in html and 'Martes' in html

def test_no_modificar_ubicacion_de_matricula(env):
    c,_=env
    post(c,'/agregar/1')
    with c.session_transaction() as s: s.update(user_id=99,role='admin',name='Admin',csrf='test')
    data={'csrf':'test','period':'2026-I','code':'C1','course':'Química','series':'200','group_name':'G1','teacher':'Docente','lab':'Lab','room':'Distinta','day':'1','start':'08:00','end':'10:00','mode':'Presencial','capacity':'1','publish':'on'}
    response=c.post('/admin/opcion/1',data=data,follow_redirects=True)
    assert 'tiene reservas o matrículas' in response.get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT room FROM options WHERE id=1').fetchone()[0]=='Aula'

def test_tres_horas_se_cuentan_desde_primera_seleccion(env):
    c,_=env
    with mod.app.app_context():
        mod.db().execute("UPDATE options SET day=3 WHERE id=3")
    post(c,'/agregar/1')
    with mod.app.app_context():
        initial=mod.db().execute("SELECT expires FROM carts WHERE status='open'").fetchone()[0]
    post(c,'/agregar/3')
    with mod.app.app_context():
        assert mod.db().execute("SELECT expires FROM carts WHERE status='open'").fetchone()[0]==initial
        assert mod.db().execute("SELECT count(*) FROM selections WHERE status='reserved'").fetchone()[0]==2

def test_publicacion_rechaza_conflicto_de_aula(env):
    c,_=env
    with c.session_transaction() as s: s.update(user_id=99,role='admin',name='Admin',csrf='test')
    data={'csrf':'test','period':'2026-I','code':'C2','course':'Biología','series':'200','group_name':'G1','teacher':'Otro docente','lab':'Lab','room':'Aula','day':'1','start':'08:30','end':'10:00','mode':'Presencial','capacity':'1','publish':'on'}
    response=c.post('/admin/opcion/3',data=data,follow_redirects=True)
    assert 'Conflicto de aula o docente' in response.get_data(as_text=True)
