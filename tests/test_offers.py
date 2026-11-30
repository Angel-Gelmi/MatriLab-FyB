from datetime import timedelta

import pytest

import app as mod


@pytest.fixture
def admin(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'oferta.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        db.execute("INSERT INTO lab_limits VALUES('lab','aula',15),('otro lab','otra aula',15)")
        db.execute("INSERT INTO users(code,name,password,role) VALUES('ADM','Admin','hash','admin')")
        for code,day,start,end in [('C1',1,'08:00','10:00'),('C2',1,'10:00','12:00')]:
            db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I',?,'Curso',200,'G1','Docente','Lab','Aula',?,?,?,'Presencial',2,0)",(code,day,start,end))
    client=mod.app.test_client()
    with client.session_transaction() as session: session.update(user_id=1,csrf='test')
    return client


def test_publicacion_completa_y_bloqueo_de_cambios(admin):
    response=admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'Oferta publicada' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==2
        assert {row[0] for row in mod.db().execute('SELECT capacity FROM options')}=={15}


def test_secuencia_excel_revision_validacion_y_publicacion(admin):
    from io import BytesIO
    from openpyxl import Workbook
    book = Workbook()
    sheet = book.active
    sheet['A1'] = 'Laboratorio 1 Aula A 2026-I'
    sheet['B3'] = 'Viernes'
    sheet['A4'] = '08:00 - 09:00'
    sheet['B4'] = 'FB-300'
    sheet['C4'] = 'Farmacologia\nG1'
    stream = BytesIO()
    book.save(stream)
    stream.seek(0)
    page = admin.get('/admin?view=importacion').get_data(as_text=True)
    assert 'Pasos para publicar horarios' in page and 'type="file"' in page
    response = admin.post('/admin/importar', data={'csrf': 'test', 'file': (stream, 'horario.xlsx')}, follow_redirects=True)
    assert response.status_code == 200
    assert 'FB-300' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=0').fetchone()[0] == 2
    admin.post(response.request.path,data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        mod.db().execute("INSERT OR IGNORE INTO lab_limits SELECT lower(lab),lower(room),15 FROM options")
    validation = admin.get('/admin/publicacion').get_data(as_text=True)
    assert 'Continuar a publicar' in validation
    assert 'action="/admin/publicar"' not in validation
    confirmation = admin.get('/admin/publicacion?paso=publicar').get_data(as_text=True)
    assert 'action="/admin/publicar"' in confirmation
    admin.post('/admin/publicar', data={'csrf': 'test', 'confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0] == 1
    published = admin.get('/admin/publicacion').get_data(as_text=True)
    assert 'Programar inscripción' in published
    assert 'action="/admin/publicar"' not in published


def test_vista_previa_no_publica_y_confirmacion_revalida(admin):
    page=admin.get('/admin/publicacion')
    assert page.status_code==200 and 'Resumen de la oferta' in page.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0
        mod.db().execute("UPDATE options SET start='09:00' WHERE id=2")
    response=admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'Conflicto' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0


def test_modulos_filtros_y_paginacion_sin_perder_bloques(admin):
    for view in ('resumen','oferta','importacion','laboratorios','periodos','matriculas','usuarios'):
        assert admin.get('/admin',query_string={'view':view}).status_code==200
    with mod.app.app_context():
        c=mod.db()
        c.execute("INSERT INTO option_blocks(option_id,day,start,end,teacher,lab,room,mode) VALUES(1,3,'15:00','17:00','','Otro laboratorio','B','Presencial')")
        for i in range(25):
            c.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) SELECT period,?, ?,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published FROM options WHERE id=2",(f'X{i}',f'Extra {i:02}'))
    page=admin.get('/admin?view=oferta&day=3&lab=Otro+laboratorio').get_data(as_text=True)
    assert '1 horario' in page and 'C1' in page
    page=admin.get('/admin?view=oferta&page=2').get_data(as_text=True)
    assert 'Página 2 de 2' in page
    assert '27 horarios' in page
    assert admin.get('/admin?view=inexistente').status_code==404


def test_indicadores_no_duplican_plazas_de_bloques_conjuntos(admin):
    from matrilab.services.admin_views import build_view
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        c=mod.db()
        c.execute("INSERT INTO users(code,name,password,role) VALUES('E1','Estudiante','hash','student')")
        c.execute("INSERT INTO option_blocks(option_id,day,start,end,teacher,lab,room,mode) VALUES(1,3,'15:00','17:00','','Lab','Aula','Presencial')")
        c.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,'confirmed',?)",(mod.stamp(mod.now()),))
        data=build_view(c,'2026-I',{})
        assert data['stats']['students']==1
        assert data['stats']['confirmed']==1
        assert data['stats']['capacity']==30
        assert data['stats']['available']==29
        assert data['labs'][0]['capacity']==30
    with admin.session_transaction() as session: session['user_id']=2
    assert admin.get('/admin?view=matriculas').status_code==403
    assert admin.get('/admin/publicacion').status_code==403


def test_revision_corrige_horas_sin_serie_y_conserva_cupo(admin):
    page=admin.get('/admin/opcion/1').get_data(as_text=True)
    for field in ('series','capacity'):
        assert f'name="{field}"' not in page
    data={'csrf':'test','period':'2026-I','code':'C1','course':'Curso','group_name':'G1','teacher':'','lab':'Lab','room':'Aula','day':'1','mode':'Presencial',
          'capacity':'99','start':'07:00','end':'09:00','series':'999'}
    assert admin.post('/admin/opcion/1',data=data).status_code==302
    with mod.app.app_context():
        row=mod.db().execute('SELECT capacity,start,end FROM options WHERE id=1').fetchone()
        assert tuple(row)==(15,'07:00','09:00')


def test_publicar_sin_serie_exige_horas_reales(admin):
    with mod.app.app_context(): mod.db().execute('UPDATE options SET series=0')
    response=admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'Oferta publicada' in response.get_data(as_text=True)


def test_publicacion_no_inventa_horas_del_excel(admin):
    with mod.app.app_context(): mod.db().execute("UPDATE options SET start='',end='' WHERE id=1")
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0


def test_oferta_publicada_admite_borradores_y_rechaza_cruces(admin):
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    response=admin.post('/admin/nueva',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'Revisar horario de laboratorio' in response.get_data(as_text=True)
    data={'csrf':'test','period':'2026-I','code':'C1','course':'Curso','series':'200','group_name':'G1','teacher':'Docente','lab':'Lab','room':'Aula','day':'1','start':'08:00','end':'11:00','mode':'Presencial','capacity':'2'}
    assert 'Conflicto' in admin.post('/admin/opcion/1',data=data,follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context(): assert mod.db().execute('SELECT end FROM options WHERE id=1').fetchone()[0]=='10:00'


def test_publicacion_rechaza_conflicto_sin_publicar_parcialmente(admin):
    with mod.app.app_context(): mod.db().execute("UPDATE options SET start='09:00' WHERE id=2")
    response=admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    assert 'conflicto' in response.get_data(as_text=True).lower()
    with mod.app.app_context(): assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0


def test_aforo_definido_impide_publicar_cupo_excesivo(admin):
    admin.post('/admin/aforo',data={'csrf':'test','lab':'Lab','room':'Aula','capacity':'1'})
    assert 'supera el aforo' in admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0


def test_excel_de_otro_semestre_queda_visible_como_borrador(admin):
    from io import BytesIO
    from openpyxl import Workbook
    book=Workbook(); sheet=book.active
    sheet['A1']='Laboratorio 1 Aula A 2025-I'
    sheet['B3']='Lunes'; sheet['A4']='07:00 - 09:00'
    sheet['B4']='REF-01'; sheet['C4']='Curso de referencia\nG1'
    stream=BytesIO(); book.save(stream); stream.seek(0)
    response=admin.post('/admin/importar',data={'csrf':'test','file':(stream,'referencia.xlsx')},follow_redirects=True)
    assert 'REF-01' in response.get_data(as_text=True)
    admin.post(response.request.path,data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        row=mod.db().execute("SELECT period,published,raw FROM options WHERE code='REF-01'").fetchone()
        assert row['period']=='2026-I' and row['published']==0
        assert '2025-I' in row['raw']


def test_duplicados_requieren_revision_que_caduca_al_editar(admin):
    from matrilab.services.offers import duplicate_pairs
    import re
    with mod.app.app_context():
        conn=mod.db()
        conn.execute("UPDATE options SET code='C1',start='08:00',end='10:00',mode='Virtual',teacher='Por asignar',lab='',room=''")
        rows=conn.execute('SELECT * FROM options ORDER BY id').fetchall()
        fingerprint=duplicate_pairs(rows,{o['id']:mod.blocks(o) for o in rows})[0]['fingerprint']
    page=admin.get('/admin?view=oferta').get_data(as_text=True)
    visible_fingerprint=re.search(r'name="fingerprint" value="([a-f0-9]+)"',page)[1]
    assert visible_fingerprint==fingerprint
    assert 'Posible duplicado' in admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    admin.post('/admin/duplicados',data={'csrf':'test','fingerprint':fingerprint,'distinct':'si'})
    with mod.app.app_context():
        mod.db().execute("UPDATE options SET origin='Hoja corregida!B4' WHERE id=2")
    assert 'Posible duplicado' in admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    with mod.app.app_context():
        rows=mod.db().execute('SELECT * FROM options ORDER BY id').fetchall()
        fingerprint=duplicate_pairs(rows,{o['id']:mod.blocks(o) for o in rows})[0]['fingerprint']
    admin.post('/admin/duplicados',data={'csrf':'test','fingerprint':fingerprint,'distinct':'si'})
    assert 'Oferta publicada' in admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)


def test_bloques_agrupados_se_muestran_y_detectan_cruces(admin):
    with mod.app.app_context():
        db = mod.db()
        db.execute("UPDATE options SET code='C1', day=3, start='08:00', end='10:00' WHERE id=2")
    response = admin.post('/admin/opcion/1/agrupar', data={'csrf':'test', 'source':'2'}, follow_redirects=True)
    with mod.app.app_context():
        db = mod.db()
        assert db.execute('SELECT count(*) FROM option_blocks WHERE option_id=1').fetchone()[0] == 1
        assert db.execute('SELECT count(*) FROM options').fetchone()[0] == 1
        cursor = db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C3','Otro curso',200,'G1','Otro docente','Otro lab','Otra aula',3,'09:00','11:00','Presencial',2,0)")
        other_id = cursor.lastrowid
        db.execute("INSERT INTO users(code,name,password,role) VALUES('E1','Estudiante','hash','student')")
        db.execute('UPDATE settings SET enroll_start=?, enroll_end=?', (mod.stamp(mod.now()-timedelta(hours=1)), mod.stamp(mod.now()+timedelta(hours=4))))
    response = admin.post('/admin/publicar', data={'csrf':'test','confirm':'si'}, follow_redirects=True)
    assert 'Oferta publicada' in response.get_data(as_text=True)
    with admin.session_transaction() as session: session.update(user_id=2, csrf='test')
    page = admin.get('/estudiante').get_data(as_text=True)
    assert 'Lunes' in page and 'Miércoles' in page
    admin.post('/agregar/1', data={'csrf':'test','confirm':'si'})
    response = admin.post(f'/agregar/{other_id}', data={'csrf':'test','confirm':'si'}, follow_redirects=True)
    assert 'se cruza' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM selections WHERE status='reserved'").fetchone()[0] == 1


def test_separar_bloque_preserva_opciones_en_borrador(admin):
    with mod.app.app_context():
        mod.db().execute("UPDATE options SET code='C1', day=3 WHERE id=2")
    admin.post('/admin/opcion/1/agrupar', data={'csrf':'test', 'source':'2'})
    with mod.app.app_context():
        block_id = mod.db().execute('SELECT id FROM option_blocks').fetchone()[0]
    admin.post(f'/admin/bloque/{block_id}/separar', data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options WHERE published=0').fetchone()[0] == 2
        assert mod.db().execute('SELECT count(*) FROM option_blocks').fetchone()[0] == 0


def test_alternativa_si_ultima_vacante_se_ocupa_durante_la_eleccion(admin):
    with mod.app.app_context():
        db = mod.db()
        db.execute("UPDATE options SET code='C1', group_name='G2' WHERE id=2")
        db.execute("UPDATE options SET published=1, capacity=1")
        db.execute("INSERT INTO users(code,name,password,role) VALUES('E1','Ana','hash','student'),('E2','Diego','hash','student')")
        db.execute('UPDATE settings SET enroll_start=?, enroll_end=?', (mod.stamp(mod.now()-timedelta(hours=1)), mod.stamp(mod.now()+timedelta(hours=4))))
        db.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(3,1,'confirmed',?)", (mod.stamp(mod.now()),))
    with admin.session_transaction() as session: session.update(user_id=2, csrf='test')
    response=admin.post('/agregar/1',data={'csrf':'test','confirm':'si'},follow_redirects=True)
    page=response.get_data(as_text=True)
    assert 'ya no tiene vacantes' in page
    assert 'Alternativas para Curso' in page
    assert '10:00-12:00' in page
    assert 'action="/agregar/2"' in page and 'Elegir alternativa' in page
    with mod.app.app_context():
        assert mod.db().execute("SELECT count(*) FROM selections WHERE user_id=2").fetchone()[0] == 0
        mod.db().execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(3,2,'confirmed',?)", (mod.stamp(mod.now()),))
    page=admin.post('/agregar/1',data={'csrf':'test','confirm':'si'},follow_redirects=True).get_data(as_text=True)
    assert 'No hay alternativas compatibles disponibles' in page


def test_eliminar_seleccionados_requiere_confirmacion_y_limpia_bloques(admin):
    with mod.app.app_context():
        mod.db().execute("INSERT INTO option_blocks(option_id,day,start,end,teacher,lab,room,mode) VALUES(1,3,'15:00','17:00','','Lab','Aula','Presencial')")
    data={'csrf':'test','period':'2026-I','selected':'1'}
    page=admin.post('/admin/horarios/eliminar',data=data)
    assert b'name="ids" value="1"' in page.data
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==2
    admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I','ids':'1','confirm':'si'})
    with mod.app.app_context():
        assert [r['id'] for r in mod.db().execute('SELECT id FROM options')]==[2]
        assert mod.db().execute('SELECT count(*) FROM option_blocks').fetchone()[0]==0


def test_eliminar_todos_fija_la_seleccion_y_protege_nuevos(admin):
    page=admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I','scope':'all'})
    assert b'name="ids" value="1,2"' in page.data
    with mod.app.app_context():
        mod.db().execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) SELECT period,'NUEVO',course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published FROM options WHERE id=1")
    admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I','ids':'1,2','confirm':'si'})
    with mod.app.app_context():
        assert [r['code'] for r in mod.db().execute('SELECT code FROM options')]==['NUEVO']


@pytest.mark.parametrize('change',["UPDATE options SET published=1 WHERE id=2", "UPDATE options SET period='OTRO' WHERE id=2", "DELETE FROM options WHERE id=2", "INSERT INTO selections(user_id,option_id,status,created) VALUES(1,2,'confirmed','2026-01-01')"])
def test_eliminacion_invalida_no_borra_parcialmente(admin,change):
    with mod.app.app_context(): mod.db().execute(change)
    admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I','ids':'1,2','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT id FROM options WHERE id=1').fetchone()


def test_eliminacion_permisos_csrf_y_seleccion_vacia(admin):
    assert admin.post('/admin/horarios/eliminar',data={'period':'2026-I','scope':'all'}).status_code==400
    admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT count(*) FROM options').fetchone()[0]==2
        mod.db().execute("UPDATE users SET role='student' WHERE id=1")
    assert admin.post('/admin/horarios/eliminar',data={'csrf':'test','period':'2026-I','scope':'all'}).status_code==403


def test_diagnostico_enumera_todos_los_campos_y_publicacion_coincide(admin):
    from matrilab.services.admin_views import build_view
    with mod.app.app_context():
        c=mod.db()
        c.execute("UPDATE options SET code='',course='',group_name='',lab='',room='',start='',end='',teacher='' WHERE id=1")
        row=next(o for o in build_view(c,'2026-I',{})['all_options'] if o['id']==1)
        assert len(row['issues'])==7
        for message in row['issues']:
            with pytest.raises(ValueError) as error: mod.validate_publication(c,'2026-I')
            assert message in str(error.value)
        assert row['pending']
    page=admin.get('/admin?view=oferta').get_data(as_text=True)
    assert 'Falta nombre del curso' in page and 'falta hora de inicio' in page
    assert 'falta aula' in admin.get('/admin/opcion/1').get_data(as_text=True)


def test_diagnostico_virtual_docente_opcional_y_bloque_adicional(admin):
    from matrilab.services.admin_views import build_view
    with mod.app.app_context():
        c=mod.db()
        c.execute("UPDATE options SET mode='Virtual',lab='',room='',teacher='' WHERE id=1")
        row=next(o for o in build_view(c,'2026-I',{})['all_options'] if o['id']==1)
        assert not row['issues']
        c.execute("INSERT INTO option_blocks(option_id,day,start,end,teacher,lab,room,mode) VALUES(1,0,'25:00','','','','','Virtual')")
        row=next(o for o in build_view(c,'2026-I',{})['all_options'] if o['id']==1)
        assert len(row['issues'])==3
        assert all('Bloque 2:' in issue for issue in row['issues'])


def test_formulario_sin_grupo_conserva_identidad_y_permite_vacio(admin):
    page=admin.get('/admin/opcion/1').get_data(as_text=True)
    assert 'name="group_name"' not in page
    data={'csrf':'test','period':'2026-I','code':'C1','course':'Curso','teacher':'','lab':'Lab','room':'Aula','day':'1','mode':'Presencial'}
    admin.post('/admin/opcion/1',data=data)
    with mod.app.app_context():
        assert mod.db().execute('SELECT group_name FROM options WHERE id=1').fetchone()[0]=='G1'
        mod.db().execute("UPDATE options SET group_name='' WHERE id=2")
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        row=mod.db().execute('SELECT published,group_name FROM options WHERE id=2').fetchone()
        assert row['published']==1 and row['group_name']=='Horario 2'


def test_vista_previa_horario_visual_muestra_bloques_y_errores(admin):
    page=admin.get('/admin?view=oferta&display=grid').get_data(as_text=True)
    assert 'timetable-grid' in page and '08:00' in page and '/admin/opcion/1' in page
    with mod.app.app_context(): mod.db().execute("UPDATE options SET start='' WHERE id=1")
    page=admin.get('/admin?view=oferta&display=grid').get_data(as_text=True)
    assert '1 horario no tiene' in page
