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
        d.execute("INSERT INTO users(code,name,password,role) VALUES('ADM','Admin',?,'admin')",(generate_password_hash('password'),))
        for code,course,day,start in [('C1','Química',1,'08:00'),('C1','Química',2,'08:00'),('C2','Biología',1,'08:30')]:
            d.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I',?,?,200,'G1','Docente','Lab','Aula',?,?,?,'Presencial',1,1)",(code,course,day,start,'10:00'))
        d.execute("UPDATE options SET group_name='G2' WHERE id=2")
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


def test_estudiante_no_puede_quitar_ni_cambiar_matricula_ajena(env):
    c,signin=env
    post(c,'/agregar/1'); post(c,'/confirmar')
    signin(2)
    post(c,'/quitar/1')
    c.post('/cambiar/1/2',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        rows=mod.db().execute('SELECT user_id,option_id,status FROM selections').fetchall()
        assert [tuple(row) for row in rows]==[(1,1,'confirmed')]


def test_csrf_invalido_o_unicode_no_produce_error_interno(env):
    c,_=env
    for value in ('','inválido'):
        assert c.post('/agregar/1',data={'csrf':value}).status_code==400
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM selections').fetchone()[0]==0


@pytest.mark.parametrize('serie',[100,200,300,400,500])
def test_filtro_cinco_series_no_reserva_al_consultar(env,serie):
    c,_=env
    with mod.app.app_context():
        mod.db().execute('UPDATE options SET series=? WHERE id=1',(serie,))
    page=c.get(f'/estudiante?serie={serie}').get_data(as_text=True)
    assert 'C1' in page
    assert 'C2' in page
    assert '<nav class="series"' not in page
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM selections').fetchone()[0]==0


def test_reserva_persiste_en_otra_sesion_sin_reiniciar_reloj(env):
    c,_=env; post(c,'/agregar/1')
    with mod.app.app_context(): original=mod.db().execute('SELECT expires FROM carts').fetchone()[0]
    other=mod.app.test_client()
    with other.session_transaction() as session: session.update(user_id=1,csrf='other')
    assert 'Reservado' in other.get('/estudiante').get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT expires FROM carts').fetchone()[0]==original

def test_confirmacion_revalida_cupo_y_no_confirma_parcialmente(env):
    c,_=env
    post(c,'/agregar/1')
    with mod.app.app_context():
        mod.db().execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,'confirmed',?)",(mod.stamp(mod.now()),))
    assert 'ya no tiene vacantes' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT status FROM selections WHERE user_id=1').fetchone()[0]=='reserved'

def test_cruce_y_cambio_atomico(env):
    c,_=env; post(c,'/agregar/1')
    assert 'se cruza' in post(c,'/agregar/3').get_data(as_text=True)
    post(c,'/confirmar')
    preview=post(c,'/cambiar/1/2')
    assert 'Confirmar operación' in preview.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='confirmed'
    assert 'Cambio confirmado' in c.post('/cambiar/1/2',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context(): assert [x[0] for x in mod.db().execute('SELECT status FROM selections ORDER BY id')]==['changed','confirmed']

def test_vencimiento_libera(env):
    c,_=env; post(c,'/agregar/1')
    with mod.app.app_context(): mod.db().execute('UPDATE carts SET expires=?',(mod.stamp(mod.now()-timedelta(seconds=1)),))
    assert 'No hay reservas vigentes' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='expired'

def test_lectura_excel_real():
    from pathlib import Path
    import os
    sample = os.environ.get('MATRILAB_REFERENCE_XLSX')
    if not sample: pytest.skip('Ejemplo externo optativo: MATRILAB_REFERENCE_XLSX')
    p=Path(sample)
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
    assert 'La impresión incluye solo los bloques confirmados' in html

def test_conflicto_ofrece_alternativa_disponible(env):
    c,_=env
    post(c,'/agregar/3')
    html=c.get('/estudiante').get_data(as_text=True)
    assert 'Este horario se cruza con Biología' in html
    assert 'Alternativas disponibles' in html and 'Martes' in html

def test_no_modificar_ubicacion_de_matricula(env):
    c,_=env
    post(c,'/agregar/1')
    with c.session_transaction() as s: s.update(user_id=3,role='admin',name='Admin',csrf='test')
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

def test_opcion_publicada_no_se_edita_individualmente(env):
    c,_=env
    with c.session_transaction() as s: s.update(user_id=3,role='admin',name='Admin',csrf='test')
    data={'csrf':'test','period':'2026-I','code':'C2','course':'Biología','series':'200','group_name':'G1','teacher':'Otro docente','lab':'Lab','room':'Aula','day':'1','start':'08:30','end':'10:00','mode':'Presencial','capacity':'1','publish':'on'}
    response=c.post('/admin/opcion/3',data=data,follow_redirects=True)
    assert 'oferta se publica completa' in response.get_data(as_text=True).lower()


def test_matricula_confirmada_no_permite_agregar_fuera_de_rectificacion(env):
    c,_ = env
    with mod.app.app_context():
        d=mod.db()
        d.execute("UPDATE settings SET change_start=NULL,change_end=NULL")
        d.execute("UPDATE options SET day=3 WHERE id=3")
    post(c,'/agregar/1')
    post(c,'/confirmar')
    response=post(c,'/agregar/3')
    assert 'rectificación' in response.get_data(as_text=True).lower()
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM selections").fetchone()[0] == 1


def test_plazo_inicial_no_se_extiende_al_ampliar_cierre(env):
    c,_ = env
    with mod.app.app_context():
        d=mod.db()
        end=mod.stamp(mod.now()+timedelta(minutes=30))
        d.execute("UPDATE settings SET enroll_end=?",(end,))
    post(c,'/agregar/1')
    with mod.app.app_context():
        cart=mod.db().execute("SELECT expires FROM carts WHERE status='open'").fetchone()
        assert cart['expires'] == end


def test_cierre_adelantado_no_se_extiende_al_volver_a_ampliar(env, monkeypatch):
    from datetime import datetime, timezone
    start = datetime(2026, 1, 2, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(mod, 'now', lambda: start)
    c,_ = env
    with mod.app.app_context():
        mod.db().execute("UPDATE settings SET enroll_start=?,enroll_end=?,change_start=NULL,change_end=NULL",(mod.stamp(start-timedelta(hours=1)),mod.stamp(start+timedelta(hours=5))))
    post(c,'/agregar/1')
    with c.session_transaction() as s:
        s.update(user_id=3,role='admin',name='Admin',csrf='test')
    def dates(end):
        return c.post('/admin/fechas', data={'csrf':'test','period':'2026-I',
            'enroll_start':(start-timedelta(hours=1)).astimezone(mod.ZoneInfo('America/Lima')).strftime('%Y-%m-%dT%H:%M'),
            'enroll_end':end.astimezone(mod.ZoneInfo('America/Lima')).strftime('%Y-%m-%dT%H:%M'),
            'change_start':'','change_end':''},follow_redirects=True)
    dates(start+timedelta(hours=1))
    dates(start+timedelta(hours=5))
    with mod.app.app_context():
        assert mod.db().execute('SELECT expires FROM carts').fetchone()[0] == mod.stamp(start+timedelta(hours=1))
    monkeypatch.setattr(mod, 'now', lambda: start+timedelta(hours=1))
    with c.session_transaction() as s:
        s.update(user_id=1,role='student',name='Alumno',csrf='test')
    assert 'No hay reservas vigentes' in post(c,'/confirmar').get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT status FROM selections').fetchone()[0] == 'expired'


def test_ampliar_fecha_tras_cierre_no_revive_reserva(env, monkeypatch):
    from datetime import datetime, timezone
    start=datetime(2026,1,2,12,0,tzinfo=timezone.utc)
    monkeypatch.setattr(mod, 'now', lambda: start)
    c,_=env
    with mod.app.app_context():
        mod.db().execute("UPDATE settings SET enroll_start=?,enroll_end=?,change_start=NULL,change_end=NULL",(mod.stamp(start-timedelta(hours=1)),mod.stamp(start+timedelta(hours=1))))
    post(c,'/agregar/1')
    monkeypatch.setattr(mod,'now',lambda: start+timedelta(hours=2))
    with c.session_transaction() as s: s.update(user_id=3,role='admin',name='Admin',csrf='test')
    c.post('/admin/fechas',data={'csrf':'test','period':'2026-I','enroll_start':'2026-01-02T06:00','enroll_end':'2026-01-02T12:00','change_start':'','change_end':''},follow_redirects=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='expired'
        assert mod.db().execute('SELECT status FROM carts').fetchone()[0]=='expired'


def test_cambiar_periodo_con_datos_requiere_transicion(env):
    c,_=env
    with c.session_transaction() as s: s.update(user_id=3,role='admin',name='Admin',csrf='test')
    result=c.post('/admin/fechas',data={'csrf':'test','period':'2027-I','enroll_start':'','enroll_end':'','change_start':'','change_end':''},follow_redirects=True)
    assert 'requiere la transición administrativa' in result.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.config()['period']=='2026-I'


def test_sesion_falsificada_no_concede_permisos_administrativos(env):
    c,_=env
    with c.session_transaction() as s:
        s.update(user_id=1,role='admin',name='Otro',csrf='test')
    assert c.get('/admin').status_code == 403


def test_usuario_eliminado_pierde_acceso(env):
    c,_=env
    with mod.app.app_context():
        mod.db().execute('DELETE FROM users WHERE id=1')
    assert c.get('/estudiante').status_code == 302


def test_demasiados_intentos_impiden_entrada_temporalmente(env):
    c,_=env
    with c.session_transaction() as s: s.clear()
    c.get('/login')
    with c.session_transaction() as s: token=s['csrf']
    for _ in range(5):
        c.post('/login',data={'csrf':token,'code':'A','password':'incorrecta'})
    response=c.post('/login',data={'csrf':token,'code':'A','password':'password'})
    assert 'intentos' in response.get_data(as_text=True).lower()
    with c.session_transaction() as s:
        assert not s.get('user_id')


def test_solo_administracion_puede_importar_estudiantes(env):
    from io import BytesIO
    from openpyxl import Workbook
    c,_=env
    assert c.get('/admin/estudiantes/plantilla').status_code == 403
    with c.session_transaction() as s: s.update(user_id=3,csrf='test')
    assert c.get('/admin/estudiantes/plantilla').status_code == 200
    book=Workbook(); sheet=book.active
    sheet.append(['apellidos','nombres','codigo_universitario','celular'])
    sheet.append(['Apellido','Nombre','00012345','900000000'])
    stream=BytesIO(); book.save(stream); book.close(); stream.seek(0)
    response=c.post('/admin/estudiantes/importar',data={'csrf':'test','file':(stream,'alumnos.xlsx')})
    assert response.status_code == 302
    review_url=response.location
    assert '00012345' in c.get(review_url).get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM users WHERE code='00012345'").fetchone()[0] == 0
    c.post(review_url,data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM users WHERE code='00012345'").fetchone()[0] == 1
    with c.session_transaction() as s: s.clear()
    c.get('/login')
    with c.session_transaction() as s: token=s['csrf']
    response=c.post('/login',data={'csrf':token,'code':'00012345','password':'00012345'})
    assert response.status_code == 302
    with c.session_transaction() as s: assert s.get('user_id')


def test_estudiante_cambia_su_contrasena_con_la_actual(env):
    c,_=env
    wrong=c.post('/estudiante/contrasena',data={'csrf':'test','current':'incorrecta','new':'nueva123','repeat':'nueva123'},follow_redirects=True)
    assert 'incorrecta' in wrong.get_data(as_text=True)
    with mod.app.app_context():
        old=mod.db().execute('SELECT password FROM users WHERE id=1').fetchone()[0]
        assert mod.check_password_hash(old,'password')
    response=c.post('/estudiante/contrasena',data={'csrf':'test','current':'password','new':'nueva123','repeat':'nueva123'},follow_redirects=True)
    assert 'contraseña actualizada' in response.get_data(as_text=True).lower()
    with mod.app.app_context():
        updated=mod.db().execute('SELECT password FROM users WHERE id=1').fetchone()[0]
        assert mod.check_password_hash(updated,'nueva123')


def test_reporte_y_perfil_son_exclusivos_de_administracion(env):
    c,_=env
    assert c.get('/admin/matriculas.xlsx').status_code == 403
    assert c.post('/admin/estudiantes/1/perfil',data={'csrf':'test','surnames':'A','names':'B','phone':'900000000'}).status_code == 403
    with c.session_transaction() as s: s.update(user_id=3,csrf='test')
    response=c.post('/admin/estudiantes/1/perfil',data={'csrf':'test','surnames':'A','names':'B','phone':'900000000'},follow_redirects=True)
    assert 'Perfil actualizado' in response.get_data(as_text=True)
    report=c.get('/admin/matriculas.xlsx')
    assert report.status_code == 200 and report.data[:2] == b'PK'


def test_aviso_de_salida_dispone_de_timer_solo_si_hay_reservas(env):
    c,_=env
    import re
    def tiene_timer(html):
        return bool(re.search(r'class="[^"]*\btimer\b[^"]*"', html))
    html = c.get('/estudiante').get_data(as_text=True)
    # El controlador permanece cargado para las reservas agregadas por fetch.
    # El aviso solo se activa mientras existe un vencimiento pendiente.
    assert 'reservation.js' in html
    assert not tiene_timer(html)
    post(c,'/agregar/1')
    assert tiene_timer(c.get('/estudiante').get_data(as_text=True))
    post(c,'/confirmar')
    assert not tiene_timer(c.get('/estudiante').get_data(as_text=True))


def test_rectificacion_exige_confirmacion_antes_de_agregar_y_retirar(env):
    c,_=env
    with mod.app.app_context():
        mod.db().execute('UPDATE settings SET enroll_start=NULL,enroll_end=NULL')
    response=post(c,'/agregar/1')
    assert 'Confirmar operación' in response.get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM selections').fetchone()[0]==0
    c.post('/agregar/1',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    response=post(c,'/quitar/1')
    assert 'Confirmar operación' in response.get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='confirmed'
    c.post('/quitar/1',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections').fetchone()[0]=='removed'


def test_cambio_fallido_tras_confirmacion_conserva_plaza_original(env):
    c,signin=env
    post(c,'/agregar/1'); post(c,'/confirmar')
    assert 'Confirmar operación' in post(c,'/cambiar/1/2').get_data(as_text=True)
    signin(2); post(c,'/agregar/2'); post(c,'/confirmar')
    signin(1)
    result=c.post('/cambiar/1/2',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'ya no tiene vacantes' in result.get_data(as_text=True)
    with mod.app.app_context():
        db=mod.db()
        assert db.execute('SELECT status FROM selections WHERE id=1').fetchone()[0]=='confirmed'
        assert db.execute("SELECT count(*) FROM selections WHERE status='confirmed'").fetchone()[0]==2


def test_rectificacion_no_cambia_a_la_misma_denominacion_de_grupo(env):
    c,_=env
    with mod.app.app_context(): mod.db().execute("UPDATE options SET group_name='G1' WHERE id=2")
    post(c,'/agregar/1'); post(c,'/confirmar')
    result=post(c,'/cambiar/1/2')
    assert 'otro horario del mismo curso' in result.get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT status FROM selections WHERE id=1').fetchone()[0]=='confirmed'


def test_restablecimiento_exige_identidad_presencial_y_revoca_sesion(env):
    c,_=env
    assert c.post('/admin/estudiantes/1/restablecer',data={'csrf':'test','identity':'si'}).status_code==403
    other=mod.app.test_client()
    with other.session_transaction() as s: s.update(user_id=1,csrf='test')
    with c.session_transaction() as s: s.update(user_id=3,csrf='test')
    rejected=c.post('/admin/estudiantes/1/restablecer',data={'csrf':'test'},follow_redirects=True)
    assert 'verificación presencial' in rejected.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.check_password_hash(mod.db().execute('SELECT password FROM users WHERE id=1').fetchone()[0],'password')
    result=c.post('/admin/estudiantes/1/restablecer',data={'csrf':'test','identity':'si'},follow_redirects=True)
    assert 'Contraseña restablecida' in result.get_data(as_text=True)
    with mod.app.app_context():
        db=mod.db()
        assert mod.check_password_hash(db.execute('SELECT password FROM users WHERE id=1').fetchone()[0],'A')
        assert db.execute('SELECT count(*) FROM password_reset_audit WHERE admin_id=3 AND student_id=1').fetchone()[0]==1
    assert other.get('/estudiante').status_code==302
