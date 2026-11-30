"""Recorrido real con Edge; depende de requirements-dev y navegador instalado."""
from datetime import timedelta
from pathlib import Path
from threading import Thread
import os
import pytest
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash
import app as mod


def contrast_failures(page):
    return page.evaluate('''() => {
        const rgb = value => (value.match(/[\\d.]+/g)||[]).map(Number);
        const luminance = color => color.slice(0,3).map(v=>v/255)
            .map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4)
            .reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
        const failures=[];
        for (const el of document.querySelectorAll('body *')) {
            if (!el.getClientRects().length || ![...el.childNodes].some(n=>n.nodeType===3 && n.textContent.trim())) continue;
            const style=getComputedStyle(el);
            if(style.visibility==='hidden') continue;
            let parent=el, background=[255,255,255];
            while(parent) {
                const candidate=rgb(getComputedStyle(parent).backgroundColor);
                if(candidate.length===3 || candidate[3]===1){background=candidate;break;}
                parent=parent.parentElement;
            }
            const a=luminance(rgb(style.color)), b=luminance(background);
            const ratio=(Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
            const large=parseFloat(style.fontSize)>=24 || (parseFloat(style.fontSize)>=18.66 && parseInt(style.fontWeight)>=700);
            if(ratio<(large?3:4.5)) failures.push({text:el.textContent.trim().slice(0,60),ratio});
        }
        return failures;
    }''')


def test_recorrido_y_anchos_de_pantalla(tmp_path):
    playwright=pytest.importorskip('playwright.sync_api')
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'browser.sqlite'),SECRET_KEY='browser-test',SESSION_COOKIE_SECURE=False)
    with mod.app.app_context():
        mod.init_db(); conn=mod.db(); instant=mod.now()
        conn.execute("INSERT INTO users(code,name,password,role) VALUES('E1','Ana Rojas','' ,'student'),('ADM','Administracion','' ,'admin')")
        conn.execute('UPDATE users SET password=?',(generate_password_hash('test-password'),))
        conn.execute('UPDATE settings SET enroll_start=?,enroll_end=?',(mod.stamp(instant-timedelta(hours=1)),mod.stamp(instant+timedelta(hours=4))))
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','FB-200','Quimica farmaceutica',200,'G1','Por asignar','Laboratorio 1','Aula A',1,'08:00','10:00','Presencial',15,1)")
        conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','FB-300','Taller de tarde',300,'G2','Por asignar','Laboratorio 1','Aula A',2,'18:00','20:00','Presencial',15,1)")
        for day, course in enumerate(('Bioquímica y análisis clínico', 'Microbiología farmacéutica', 'Química orgánica', 'Farmacognosia y productos naturales', 'Tecnología farmacéutica'), 2):
            conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I',?,?,200,'A','María Torres','Laboratorio 1','Aula A',?,'08:00','10:00','Presencial',15,1)", (f'FB-{day}', course, day))
    server=make_server('127.0.0.1',0,mod.app,threaded=True)
    thread=Thread(target=server.serve_forever,daemon=True); thread.start()
    artifacts=Path('.test-artifacts'); artifacts.mkdir(exist_ok=True)
    try:
        with playwright.sync_playwright() as p:
            browser=p.chromium.launch(channel=os.environ.get('MATRILAB_BROWSER','msedge'),headless=True)
            for width in (320,768,1280):
                context=browser.new_context(viewport={'width':width,'height':650 if width==1280 else 900})
                page=context.new_page()
                errors=[]; page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/login')
                page.keyboard.press('Tab')
                assert page.locator('.skip-link').evaluate('(node)=>node===document.activeElement')
                page.locator('[name=code]').fill('E1')
                page.locator('[name=password]').fill('test-password')
                page.get_by_role('button',name='Ingresar').click()
                page.wait_for_url('**/estudiante')
                assert page.get_by_role('heading',name='Elige tus laboratorios').is_visible()
                page.locator('.student-nav a[href="#configuracion"]').click()
                assert page.locator('#configuracion').get_attribute('open') is not None
                assert page.get_by_label('Contraseña actual',exact=True).is_visible()
                assert not page.locator('#oferta').is_visible()
                assert not page.locator('#mi-seleccion').is_visible()
                assert not page.locator('#mi-horario').is_visible()
                page.locator('#configuracion summary').click()
                for target in ('mi-horario', 'oferta', 'mi-seleccion'):
                    page.locator(f'.student-nav a[href="#{target}"]').click()
                    assert page.locator(f'#{target}').is_visible()
                    for other in ('mi-horario', 'oferta', 'mi-seleccion', 'configuracion'):
                        if other != target and not (target == 'oferta' and other == 'mi-seleccion'):
                            assert not page.locator(f'#{other}').is_visible()
                    page.reload()
                    assert page.locator(f'#{target}').is_visible()
                page.locator('.student-nav a[href="#contenido"]').click()
                page.locator('#schedule-mode').select_option('Virtual')
                assert not page.locator('#course-list .timetable-room').first.is_visible()
                assert page.locator('#schedule-results').inner_text() == '0 horarios encontrados'
                page.locator('#schedule-clear').click()
                assert page.locator('#course-list .timetable-room').first.is_visible()
                normal_height = page.locator('#course-list').bounding_box()['height']
                page.get_by_role('button',name='Ampliar horario',exact=True).click()
                assert page.locator('#course-list').bounding_box()['height'] > normal_height
                assert not page.locator('#mi-seleccion').is_visible()
                assert page.evaluate('document.documentElement.scrollHeight <= innerHeight + 1')
                page.get_by_role('button',name='Volver a matrícula',exact=True).click()
                assert page.locator('#mi-seleccion').is_visible()
                assert not contrast_failures(page)
                page.get_by_role('button',name='Cambiar tema').click()
                assert page.locator('html').get_attribute('data-theme')=='dark'
                assert not contrast_failures(page)
                page.reload()
                assert page.locator('html').get_attribute('data-theme')=='dark'
                page.get_by_role('button',name='Cambiar tema').click()
                page.screenshot(path=str(artifacts/f'student-{width}.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'Desbordamiento del estudiante a {width}px'
                page.get_by_role('button',name='Agregar Quimica farmaceutica',exact=False).click()
                assert page.get_by_role('dialog').is_visible()
                assert not contrast_failures(page)
                page.evaluate('window.selectionPageMarker = 42')
                page.get_by_role('button',name='Agregar a mi selección',exact=True).click()
                page.wait_for_function("document.querySelectorAll('#mi-seleccion .selected-item').length === 1")
                assert page.evaluate('window.selectionPageMarker') == 42
                assert page.locator('#course-list .chosen').count() == 1
                page.locator('#schedule-state').select_option('selected')
                assert page.locator('#course-list .timetable-cell:visible').count() == 1
                page.locator('#schedule-clear').click()
                if width == 1280:
                    assert page.locator('#mi-seleccion').bounding_box()['x'] > page.locator('#oferta').bounding_box()['x']
                    assert page.locator('.schedule-filters').bounding_box()['y'] < page.locator('#oferta').bounding_box()['y']
                page.locator('#selection-toggle').click()
                assert not page.locator('#selection-content').is_visible()
                page.locator('#selection-toggle').click()
                assert page.locator('#selection-content').is_visible()
                assert page.evaluate('document.documentElement.scrollHeight <= innerHeight + 1')
                if width == 1280:
                    assert page.locator('#oferta').bounding_box()['height'] >= 0.65 * 650
                    assert page.locator('#course-list').bounding_box()['height'] >= 0.48 * 650
                assert page.locator('#course-list').evaluate('(el) => el.clientHeight >= 120 && el.scrollHeight > el.clientHeight')
                panel_top=page.locator('#mi-seleccion').bounding_box()['y']
                page.locator('#course-list').evaluate('(el) => el.scrollTop = 400')
                assert page.locator('#mi-seleccion').bounding_box()['y']==panel_top
                assert page.locator('.timetable-heading').first.bounding_box()['y'] >= page.locator('#course-list').bounding_box()['y'] - 1
                assert page.evaluate('window.scrollY') == 0
                page.locator('#course-list').evaluate('(el) => el.scrollTop = 0')
                page.screenshot(path=str(artifacts/f'selection-{width}.png'),full_page=True)
                page.locator('#mi-seleccion').get_by_role('button',name='Quitar',exact=True).click()
                page.wait_for_function("document.querySelectorAll('#mi-seleccion .selected-item').length === 0")
                assert page.evaluate('window.selectionPageMarker') == 42
                assert page.locator('#course-list .chosen').count() == 0
                page.get_by_role('button',name='Agregar Quimica farmaceutica',exact=False).click()
                page.get_by_role('button',name='Agregar a mi selección',exact=True).click()
                page.wait_for_function("document.querySelectorAll('#mi-seleccion .selected-item').length === 1")
                dialogs=[]
                def cancel_exit(dialog):
                    dialogs.append(dialog.type); dialog.dismiss()
                page.once('dialog',cancel_exit)
                page.locator('.brand').click()
                assert dialogs==['beforeunload']
                page.get_by_role('button',name='Confirmar matrícula',exact=True).click()
                assert page.get_by_text('Matrícula confirmada.',exact=True).is_visible()
                page.get_by_role('button',name='Salir',exact=True).click()
                page.locator('[name=code]').fill('ADM')
                page.locator('[name=password]').fill('test-password')
                page.get_by_role('button',name='Ingresar').click()
                page.wait_for_url('**/admin')
                page.screenshot(path=str(artifacts/f'admin-{width}.png'),full_page=True)
                if width==1280:
                    html=page.content()
                    (artifacts/'admin-preview.html').write_text(html,encoding='utf-8')
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'Desbordamiento de administracion a {width}px'
                with mod.app.app_context(): mod.db().execute('UPDATE options SET published=0')
                page.reload()
                page.screenshot(path=str(artifacts/f'admin-draft-{width}.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert page.get_by_role('link',name='Publicar oferta completa').is_visible()
                assert not contrast_failures(page)
                for theme in ('dark','light'):
                    page.evaluate("theme => {document.documentElement.dataset.theme=theme; localStorage.setItem('matrilab-theme',theme)}",theme)
                    for view in ('resumen','oferta','importacion','laboratorios','periodos','matriculas','usuarios'):
                        page.goto(f'http://127.0.0.1:{server.server_port}/admin?view={view}')
                        assert page.locator('h1').count()==1
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), (width,theme,view)
                        assert not contrast_failures(page), (width,theme,view,contrast_failures(page))
                    page.screenshot(path=str(artifacts/f'users-{theme}-{width}.png'),full_page=True)
                page.goto(f'http://127.0.0.1:{server.server_port}/admin?view=oferta')
                page.get_by_label('Buscar curso o docente').fill('NOEXISTE')
                page.get_by_role('button',name='Aplicar filtros').click()
                page.get_by_text('0 grupos encontrados',exact=False).wait_for(state='visible')
                page.goto(f'http://127.0.0.1:{server.server_port}/admin?view=oferta&display=calendar')
                assert page.locator('.admin-calendar').is_visible()
                page.goto(f'http://127.0.0.1:{server.server_port}/admin?view=oferta&display=grid')
                assert page.locator('.timetable-grid').count() > 0
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not contrast_failures(page)
                page.goto(f'http://127.0.0.1:{server.server_port}/admin/opcion/1')
                assert page.locator('input[name=start]').is_visible()
                assert not contrast_failures(page)
                page.screenshot(path=str(artifacts/f'edit-{width}.png'),full_page=True)
                page.goto(f'http://127.0.0.1:{server.server_port}/admin/publicacion')
                assert page.get_by_role('heading',name='Resumen de la oferta').is_visible()
                assert page.get_by_role('link',name='Confirmar aforos',exact=True).is_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not contrast_failures(page)
                page.screenshot(path=str(artifacts/f'publication-review-{width}.png'),full_page=True)
                with mod.app.app_context():
                    token=mod.prepare_review(mod.db(),2,'students','2026-I',dict(changes=[dict(code='0001',action='Actualizar',previous=dict(surnames='Rojas',names='Ana',phone='00123'),new=dict(surnames='Rojas',names='Ana Maria',phone='00456'))],errors=[]),mod.now())
                page.goto(f'http://127.0.0.1:{server.server_port}/admin/importaciones/{token}')
                assert page.get_by_role('button',name='Confirmar importación').is_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                assert not contrast_failures(page)
                page.screenshot(path=str(artifacts/f'import-review-{width}.png'),full_page=True)
                assert not errors
                context.close()
                with mod.app.app_context():
                    mod.db().execute('DELETE FROM selections'); mod.db().execute('DELETE FROM carts')
                    mod.db().execute('UPDATE options SET published=1')
            browser.close()
    finally:
        server.shutdown(); thread.join(5); server.server_close()
