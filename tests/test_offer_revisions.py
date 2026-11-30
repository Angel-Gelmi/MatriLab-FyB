import pytest
import app as mod
from test_offers import admin


def form(**changes):
    data=dict(csrf='test',period='2026-I',code='C1',course='Curso',teacher='Docente',lab='Lab',room='Aula',day='2',start='08:00',end='10:00',mode='Presencial')
    data.update(changes)
    return data


def test_correction_returns_to_draft_and_republishes(admin):
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    assert admin.get('/admin/opcion/1').status_code==200
    admin.post('/admin/opcion/1',data=form())
    with mod.app.app_context():
        rows=mod.db().execute('SELECT published,day FROM options ORDER BY id').fetchall()
        assert tuple(rows[0])==(0,2) and rows[1]['published']==1
    assert 'Continuar a publicar' in admin.get('/admin/publicacion').get_data(as_text=True)
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT sum(published) FROM options').fetchone()[0]==2
        assert mod.db().execute('SELECT count(*) FROM published_offers').fetchone()[0]==1


@pytest.mark.parametrize('status',['reserved','confirmed'])
def test_occupied_schedule_protected_on_get_and_post(admin,status):
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    # A reservation may arrive after an administrator opens the edit form.
    assert admin.get('/admin/opcion/1').status_code==200
    with mod.app.app_context():
        c=mod.db()
        c.execute("INSERT INTO users VALUES(2,'S','Alumno','hash','student')")
        c.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,?,'2026-01-01')",(status,))
    for response in [admin.get('/admin/opcion/1',follow_redirects=True),admin.post('/admin/opcion/1',data=form(),follow_redirects=True)]:
        assert 'reservas o matrículas activas' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert tuple(mod.db().execute('SELECT day,published FROM options WHERE id=1').fetchone())==(1,1)
        assert mod.db().execute('SELECT status FROM selections').fetchone()[0]==status


def test_manual_add_after_publication_and_validation(admin):
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    response=admin.post('/admin/nueva',data={'csrf':'test'})
    assert response.location.endswith('/admin/opcion/3')
    # A new course sharing a teacher/room with an existing block is rejected.
    response=admin.post(response.location,data=form(code='C3',day='1'),follow_redirects=True)
    assert 'Conflicto' in response.get_data(as_text=True)
    admin.post('/admin/opcion/3',data=form(code='C3',day='3'))
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    with mod.app.app_context():
        assert mod.db().execute('SELECT sum(published) FROM options').fetchone()[0]==3


def test_period_dates_remain_editable_after_publication(admin):
    admin.post('/admin/publicar',data={'csrf':'test','confirm':'si'})
    response=admin.post('/admin/fechas',data=dict(csrf='test',period='2026-I',enroll_start='2026-12-01T08:00',enroll_end='2026-12-02T20:00',change_start='2026-12-03T08:00',change_end='2026-12-04T20:00'),follow_redirects=True)
    assert 'Fechas actualizadas' in response.get_data(as_text=True)
    with mod.app.app_context():
        assert mod.db().execute('SELECT enroll_start FROM settings').fetchone()[0].startswith('2026-12-01T13:00')
