import os, sqlite3, secrets, functools
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort, send_file, has_request_context
from werkzeug.security import generate_password_hash, check_password_hash
from matrilab.db.connection import connect
from matrilab.imports.students import plantilla
from matrilab.imports.workflows import importador_para
from matrilab.domain import Usuario, CampoNombre
from matrilab.db.repositories import RepositorioSQLite
from matrilab.services.enrollment import ServicioMatricula
from matrilab.services.import_reviews import prepare as prepare_review, retrieve as retrieve_review
from matrilab.services.reports import reporte_matriculas
from matrilab.config import session_secret
from matrilab.services.expiration import expire
from matrilab.services.periods import transition
from matrilab.services.backups import purge, recover_accounts
from matrilab.services.offers import duplicate_pairs

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config.update(SECRET_KEY=session_secret(app.instance_path), DATABASE=os.environ.get('MATRILAB_DB', os.path.join(app.instance_path, 'matrilab.sqlite')), MAX_CONTENT_LENGTH=10*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.environ.get('MATRILAB_HTTPS','').lower() in ('1','true','yes'))
DAYS=['','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']
DUMMY_PASSWORD_HASH=generate_password_hash(secrets.token_urlsafe(32))
def now(): return datetime.now(timezone.utc)
def stamp(d): return d.astimezone(timezone.utc).isoformat()
def db():
    if 'db' not in g:
        g.db=connect(app.config['DATABASE'])
    return g.db
@app.teardown_appcontext
def close_db(e):
    conn=g.pop('db',None)
    if conn: conn.close()
def init_db():
    from matrilab.db.runtime import initialize
    initialize(db(), app.config['DATABASE'], now())
def config(): return db().execute('SELECT * FROM settings WHERE id=1').fetchone()
def offer_locked(period):
    return bool(db().execute('SELECT 1 FROM published_offers WHERE period=?',(period,)).fetchone() or db().execute('SELECT 1 FROM options WHERE period=? AND published=1 LIMIT 1',(period,)).fetchone())
def active(start,end):
    return bool(start and end and start <= stamp(now()) < end)
def expiration():
    c=db(); owns_transaction=not c.in_transaction
    if owns_transaction: c.execute('BEGIN IMMEDIATE')
    try:
        expire(c,stamp(now()),config()['enroll_end'])
        if owns_transaction: c.commit()
    except BaseException:
        if owns_transaction: c.rollback()
        raise
def login_required(role=None):
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*args,**kwargs):
            if not session.get('user_id'): return redirect(url_for('login'))
            user=db().execute('SELECT id,name,role FROM users WHERE id=?',(session['user_id'],)).fetchone()
            if not user:
                session.clear(); return redirect(url_for('login'))
            version=db().execute('SELECT version FROM auth_versions WHERE user_id=?',(user['id'],)).fetchone()
            if session.get('auth_version',0)!=(version['version'] if version else 0):
                session.clear(); return redirect(url_for('login'))
            principal=Usuario.desde_registro(user)
            if not principal.permite(role): abort(403)
            g.principal=principal
            session.pop('role',None); session.pop('name',None); g.current_user=user
            return fn(*args,**kwargs)
        return inner
    return wrap
@app.before_request
def csrf():
    if request.method=='POST' and (not session.get('csrf') or not secrets.compare_digest(session['csrf'].encode(),request.form.get('csrf','').encode())): abort(400)

@app.after_request
def protect_response(response):
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='same-origin'
    response.headers['Cache-Control']='no-store'
    return response

@app.errorhandler(sqlite3.OperationalError)
def database_error(error):
    if 'db' in g: g.db.rollback()
    if 'locked' in str(error).lower() or 'busy' in str(error).lower():
        return 'El sistema está atendiendo otras operaciones. Vuelve a intentar; no se guardaron cambios parciales.',503,{'Retry-After':'2'}
    app.logger.exception('Error de almacenamiento')
    return 'No se pudo completar la operación. Inténtalo nuevamente.',500
@app.context_processor
def globals_():
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(24)
    return dict(csrf=session['csrf'],days=DAYS, settings=config(),current_time=stamp(now()))
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        code=request.form.get('code','').strip()[:128]; address=(request.remote_addr or 'desconocida')[:128]
        c=db(); c.execute('BEGIN IMMEDIATE')
        try:
            current=stamp(now()); cutoff=stamp(now()-timedelta(minutes=15))
            c.execute('DELETE FROM login_attempts WHERE attempted_at<=?',(cutoff,))
            by_code=c.execute('SELECT count(*) FROM login_attempts WHERE code=?',(code,)).fetchone()[0]
            by_address=c.execute('SELECT count(*) FROM login_attempts WHERE address=?',(address,)).fetchone()[0]
            if by_code>=5 or by_address>=30:
                c.commit(); flash('Demasiados intentos. Vuelve a intentarlo más tarde.','error'); return render_template('login.html')
            u=c.execute('SELECT * FROM users WHERE code=?',(code,)).fetchone()
            valid=check_password_hash(u['password'] if u else DUMMY_PASSWORD_HASH,request.form.get('password',''))
            if u and valid:
                version=c.execute('SELECT version FROM auth_versions WHERE user_id=?',(u['id'],)).fetchone()
                c.execute('DELETE FROM login_attempts WHERE code=?',(code,)); c.commit()
                session.clear(); session.update(user_id=u['id'],auth_version=version['version'] if version else 0,csrf=secrets.token_urlsafe(24)); return redirect(url_for('home'))
            c.execute('INSERT INTO login_attempts(code,address,attempted_at) VALUES(?,?,?)',(code,address,current)); c.commit()
            flash('Código o contraseña incorrectos.','error')
        except BaseException:
            c.rollback(); raise
    return render_template('login.html')
@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.get('/')
@login_required()
def home(): return redirect(url_for('admin' if g.current_user['role']=='admin' else 'student'))
def enrollment_service():
    # Una conexión por solicitud; las pruebas pueden inyectar el reloj existente.
    student_id=session.get('user_id') if has_request_context() else None
    return ServicioMatricula(RepositorioSQLite(db()),student_id,now)

def options():
    return enrollment_service().oferta()
def mine():
    return enrollment_service().seleccion()
def blocks(option):
    return enrollment_service().bloques(option)
@app.post('/estudiante/contrasena')
@login_required('student')
def change_password():
    current=request.form.get('current',''); new=request.form.get('new',''); repeat=request.form.get('repeat','')
    if len(new)<8 or len(new)>1024 or new!=repeat:
        flash('La nueva contraseña debe tener entre 8 y 1024 caracteres y coincidir con la confirmación.','error')
        return redirect(url_for('student'))
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        row=c.execute('SELECT password FROM users WHERE id=?',(session['user_id'],)).fetchone()
        if not row or not check_password_hash(row['password'],current):
            c.rollback(); flash('La contraseña actual es incorrecta.','error')
        else:
            c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(new),session['user_id']))
            c.execute('INSERT INTO auth_versions(user_id,version) VALUES(?,1) ON CONFLICT(user_id) DO UPDATE SET version=version+1',(session['user_id'],))
            version=c.execute('SELECT version FROM auth_versions WHERE user_id=?',(session['user_id'],)).fetchone()[0]
            c.commit(); session['auth_version']=version; flash('Contraseña actualizada.','success')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('student'))
@app.get('/estudiante')
@login_required('student')
def student():
    expiration(); serie=request.args.get('serie','200'); todas=options(); escogidas=mine(); cart=db().execute("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open' ORDER BY id DESC LIMIT 1",(session['user_id'],config()['period'])).fetchone()
    alternatives={}
    for selected in escogidas:
        choices=[]
        for o in todas:
            if o['code'].strip().casefold() != selected['code'].strip().casefold() or o['id'] == selected['id'] or o['group_name'].casefold()==selected['group_name'].casefold() or o['available'] <= 0: continue
            try: check_choice(o,selected['sid']); choices.append(o)
            except ValueError: pass
        alternatives[selected['sid']]=choices
    available=[o for o in todas if o['available']>0]
    conflicts={}
    for o in available:
        try: check_choice(o)
        except ValueError as error:
            choices=[]
            for candidate in todas:
                if candidate['id']==o['id'] or candidate['code'].strip().casefold()!=o['code'].strip().casefold() or candidate['available']<=0: continue
                try: check_choice(candidate); choices.append(candidate)
                except ValueError: pass
            conflicts[o['id']]={'message':str(error),'alternatives':choices}
    failed_id=session.pop('failed_option',None)
    failed=db().execute('SELECT * FROM options WHERE id=? AND period=? AND published=1',(failed_id,config()['period'])).fetchone() if failed_id else None
    failed_alternatives=[]
    if failed:
        for candidate in todas:
            if candidate['id']==failed['id'] or candidate['code'].strip().casefold()!=failed['code'].strip().casefold() or candidate['available']<=0: continue
            try: check_choice(candidate); failed_alternatives.append(candidate)
            except ValueError: pass
    blockmap={o['id']:blocks(o) for o in list(todas)+list(escogidas)}
    from matrilab.services.timetable import timetable
    selected={o['id']:o['status'] for o in escogidas}
    displayed={o['id']:o for o in list(available)+list(escogidas)}
    return render_template('student.html',timetables=timetable(displayed.values(),blockmap),selected=selected,offer_published=bool(todas),options=available,mine=escogidas,serie=serie,cart=cart,alternatives=alternatives,conflicts=conflicts,blockmap=blockmap,failed=failed,failed_alternatives=failed_alternatives,open_enroll=active(config()['enroll_start'],config()['enroll_end']),open_change=active(config()['change_start'],config()['change_end']))
def check_choice(option,exclude=None):
    return enrollment_service().validar_eleccion(option,exclude)
@app.post('/agregar/<int:oid>')
@login_required('student')
def add(oid):
    try:
        result=enrollment_service().agregar(oid,request.form.get('confirm')=='si')
        if result.confirmacion:
            return render_template('confirm_action.html',action=url_for('add',oid=oid),description=result.confirmacion,serie=request.form.get('serie','200'))
        flash(result.mensaje,result.categoria)
    except ValueError as error:
        session['failed_option']=oid; flash(str(error),'error')
    return redirect(url_for('student',serie=request.form.get('serie','200')))
@app.post('/quitar/<int:sid>')
@login_required('student')
def remove(sid):
    result=enrollment_service().quitar(sid,request.form.get('confirm')=='si')
    if result.confirmacion:
        return render_template('confirm_action.html',action=url_for('remove',sid=sid),description=result.confirmacion,serie='200')
    flash(result.mensaje,result.categoria)
    return redirect(url_for('student'))
@app.post('/confirmar')
@login_required('student')
def confirm():
    try:
        result=enrollment_service().confirmar()
        flash(result.mensaje,result.categoria)
    except ValueError as error:
        flash(str(error),'error')
    return redirect(url_for('student'))
@app.post('/cambiar/<int:sid>/<int:oid>')
@login_required('student')
def change(sid,oid):
    try:
        result=enrollment_service().cambiar(sid,oid,request.form.get('confirm')=='si')
        if result.confirmacion:
            return render_template('confirm_action.html',action=url_for('change',sid=sid,oid=oid),description=result.confirmacion,serie='200')
        flash(result.mensaje,result.categoria)
    except ValueError as error:
        flash(str(error),'error')
    return redirect(url_for('student'))
@app.get('/admin')
@login_required('admin')
def admin():
    expiration()
    from matrilab.services.admin_views import build_view, VIEWS
    view=request.args.get('view','resumen')
    if view not in VIEWS: abort(404)
    data=build_view(db(),config()['period'],request.args)
    duplicates=duplicate_pairs(data['all_options'],data['blockmap'])
    for pair in duplicates:
        pair['reviewed']=bool(db().execute('SELECT 1 FROM duplicate_reviews WHERE first_id=? AND second_id=? AND fingerprint=?',(pair['first'],pair['second'],pair['fingerprint'])).fetchone())
    data['stats']['duplicates']=sum(not pair['reviewed'] for pair in duplicates)
    return render_template('admin.html',**data,view=view,view_title=VIEWS[view],duplicates=duplicates,
        users=db().execute('SELECT u.id,u.code,u.name,u.role,p.surnames,p.names,p.phone,c.email FROM users u LEFT JOIN student_profiles p ON p.user_id=u.id LEFT JOIN student_contacts c ON c.user_id=u.id ORDER BY u.name').fetchall(),
        offer_locked=offer_locked(config()['period']))

@app.post('/admin/duplicados')
@login_required('admin')
def review_duplicate():
    conn=db(); conn.execute('BEGIN IMMEDIATE')
    try:
        if offer_locked(config()['period']): raise ValueError('La oferta publicada no se puede modificar.')
        rows=conn.execute('SELECT * FROM options WHERE period=? ORDER BY id',(config()['period'],)).fetchall()
        pairs=duplicate_pairs(rows,{o['id']:blocks(o) for o in rows})
        pair=next((p for p in pairs if p['fingerprint']==request.form.get('fingerprint')),None)
        if not pair or request.form.get('distinct')!='si': raise ValueError('Revisa ambos orígenes y confirma que son opciones distintas.')
        conn.execute('INSERT OR REPLACE INTO duplicate_reviews VALUES(?,?,?,?,?)',(pair['first'],pair['second'],pair['fingerprint'],session['user_id'],stamp(now())))
        conn.commit(); flash('Revisión registrada; todavía se comprobarán los conflictos de aula y docente.','success')
    except ValueError as error:
        conn.rollback(); flash(str(error),'error')
    except BaseException:
        conn.rollback(); raise
    return redirect(url_for('admin',view='oferta'))

@app.post('/admin/aforo')
@login_required('admin')
def lab_capacity():
    conn=db(); conn.execute('BEGIN IMMEDIATE')
    try:
        if offer_locked(config()['period']): raise ValueError('El aforo de la oferta publicada no se puede modificar.')
        lab=request.form.get('lab','').strip(); room=request.form.get('room','').strip()
        capacity=int(request.form.get('capacity',''))
        if not lab or not room or capacity<1: raise ValueError('Indica laboratorio, aula y aforo positivo.')
        conn.execute('INSERT INTO lab_limits VALUES(?,?,?) ON CONFLICT(lab,room) DO UPDATE SET capacity=excluded.capacity',(lab.casefold(),room.casefold(),capacity))
        conn.commit(); flash('Aforo registrado. Se verificará al publicar cada bloque presencial.','success')
    except ValueError as error:
        conn.rollback(); flash(str(error),'error')
    return redirect(url_for('admin',view='laboratorios'))
@app.post('/admin/fechas')
@login_required('admin')
def dates():
    try:
        def parse(k):
            v=request.form.get(k,'').strip()
            return stamp(datetime.fromisoformat(v).replace(tzinfo=ZoneInfo('America/Lima'))) if v else None
        vals=[parse(k) for k in ('enroll_start','enroll_end','change_start','change_end')]
        if vals[2] and (not vals[1] or vals[2] < vals[1]):
            raise ValueError('La rectificación debe comenzar después del cierre de matrícula, sin superposición.')
        if any(bool(vals[i]) != bool(vals[i+1]) or (vals[i] and vals[i]>=vals[i+1]) for i in (0,2)): raise ValueError('Cada período necesita inicio y fin en orden.')
        period=request.form['period'].strip()
        if not period: raise ValueError('Indica el semestre.')
        c=db(); c.execute('BEGIN IMMEDIATE')
        if period != config()['period'] and (
            c.execute('SELECT 1 FROM options LIMIT 1').fetchone()
            or c.execute('SELECT 1 FROM carts LIMIT 1').fetchone()
            or c.execute('SELECT 1 FROM selections LIMIT 1').fetchone()
        ):
            raise ValueError('El cambio de semestre requiere la transición administrativa con copia de recuperación.')
        expiration()
        if vals[1] is not None:
            c.execute("UPDATE carts SET expires=? WHERE status='open' AND expires>?",(vals[1],vals[1]))
        c.execute('UPDATE settings SET period=?,enroll_start=?,enroll_end=?,change_start=?,change_end=? WHERE id=1',(period,*vals))
        expiration(); c.commit(); flash('Fechas actualizadas.','success')
    except ValueError as e:
        if db().in_transaction: db().rollback()
        flash(str(e),'error')
    return redirect(url_for('admin',view='periodos'))
def backup_directory():
    from pathlib import Path
    return Path(app.config['DATABASE']).resolve().parent / 'protected-backups'

@app.route('/admin/semestre', methods=['GET','POST'])
@login_required('admin')
def new_period():
    if request.method=='POST':
        try:
            if request.form.get('confirm')!='si':
                raise ValueError('Confirma que revisaste el alcance del cambio.')
            transition(db(), app.config['DATABASE'], backup_directory(),
                       request.form.get('expected',''), request.form.get('period',''), now())
            flash('Nuevo semestre preparado. Las cuentas se conservaron y las fechas quedaron cerradas.','success')
            return redirect(url_for('admin',view='periodos'))
        except (ValueError,OSError) as error:
            flash(str(error),'error')
    counts={table:db().execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ('options','selections','carts')}
    return render_template('new_period.html',counts=counts)
@app.template_filter('lima')
def lima(v):
    return datetime.fromisoformat(v).astimezone(ZoneInfo('America/Lima')).strftime('%Y-%m-%dT%H:%M') if v else ''
@app.post('/admin/usuarios')
@login_required('admin')
def create_user():
    try:
        code=request.form['code'].strip(); name=request.form['name'].strip(); password=request.form['password']; role=request.form['role']
        if not code or not name or len(password)<8 or role not in ('admin','student'): raise ValueError('Completa los campos; la contraseña requiere al menos 8 caracteres.')
        db().execute('INSERT INTO users(code,name,password,role) VALUES(?,?,?,?)',(code,name,generate_password_hash(password),role)); flash('Usuario registrado.','success')
    except (ValueError,sqlite3.IntegrityError) as e: flash('No se pudo registrar: '+str(e),'error')
    return redirect(url_for('admin',view='usuarios'))
@app.get('/admin/estudiantes/plantilla')
@login_required('admin')
def student_template():
    return send_file(plantilla(),as_attachment=True,download_name='plantilla_estudiantes.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
@app.post('/admin/estudiantes/importar')
@login_required('admin')
def student_upload():
    file=request.files.get('file')
    if not file or not file.filename.lower().endswith('.xlsx'):
        flash('Selecciona la plantilla de estudiantes en formato .xlsx.','error')
        return redirect(url_for('admin',view='usuarios'))
    try:
        c=db(); c.execute('BEGIN IMMEDIATE')
        payload=importador_para('students').preparar(file.stream,c,config()['period'])
        token=prepare_review(c,session['user_id'],'students',config()['period'],payload,now())
        c.commit()
        return redirect(url_for('import_review',token=token))
    except ValueError as error:
        if db().in_transaction: db().rollback()
        flash(str(error),'error')
        return redirect(url_for('admin',view='usuarios'))
    except Exception:
        if db().in_transaction: db().rollback()
        app.logger.warning('No se pudo procesar el Excel de estudiantes')
        flash('No se pudo leer el archivo de estudiantes. Revisa que uses la plantilla válida.','error')
        return redirect(url_for('admin',view='usuarios'))
@app.post('/admin/estudiantes/<int:user_id>/perfil')
@login_required('admin')
def student_profile(user_id):
    surnames=request.form.get('surnames','').strip(); names=request.form.get('names','').strip(); phone=request.form.get('phone','').strip()
    if not all((surnames,names,phone)) or len(surnames)>150 or len(names)>150 or len(phone)>30:
        flash('Completa apellidos, nombres y celular con datos válidos.','error')
        return redirect(url_for('admin',view='usuarios'))
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        user=c.execute("SELECT id FROM users WHERE id=? AND role='student'",(user_id,)).fetchone()
        if not user:
            c.rollback(); abort(404)
        c.execute('INSERT INTO student_profiles(user_id,surnames,names,phone) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET surnames=excluded.surnames,names=excluded.names,phone=excluded.phone',(user_id,surnames,names,phone))
        c.execute('UPDATE users SET name=? WHERE id=?',(f'{surnames}, {names}',user_id))
        c.commit(); flash('Perfil actualizado.','success')
    except BaseException:
        if c.in_transaction: c.rollback()
        raise
    return redirect(url_for('admin',view='usuarios'))
@app.post('/admin/estudiantes/<int:user_id>/restablecer')
@login_required('admin')
def reset_student_password(user_id):
    if request.form.get('identity')!='si':
        flash('Confirma la verificación presencial del documento de identidad.','error')
        return redirect(url_for('admin',view='usuarios'))
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        user=c.execute("SELECT id,code FROM users WHERE id=? AND role='student'",(user_id,)).fetchone()
        if not user:
            c.rollback(); abort(404)
        c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(user['code']),user_id))
        c.execute('INSERT INTO auth_versions(user_id,version) VALUES(?,1) ON CONFLICT(user_id) DO UPDATE SET version=version+1',(user_id,))
        c.execute("INSERT INTO password_reset_audit(admin_id,student_id,checked_at,method) VALUES(?,?,?,'documento presencial')",(session['user_id'],user_id,stamp(now())))
        c.commit(); flash('Contraseña restablecida al código universitario.','success')
    except BaseException:
        if c.in_transaction: c.rollback()
        raise
    return redirect(url_for('admin',view='usuarios'))
@app.get('/admin/matriculas.xlsx')
@login_required('admin')
def enrollment_report():
    try:
        result=reporte_matriculas(db(),config()['period'])
    except ValueError as error:
        flash(str(error),'error'); return redirect(url_for('admin',view='matriculas'))
    return send_file(result,as_attachment=True,download_name='matriculas_confirmadas.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
def validate_publication(c,period):
    rows=c.execute('SELECT * FROM options WHERE period=? ORDER BY id',(period,)).fetchall()
    if not rows: raise ValueError('La oferta no contiene opciones para publicar.')
    grouped={o['id']:blocks(o) for o in rows}
    from matrilab.services.offer_validation import publication_issues
    issues=publication_issues(c,rows,grouped)
    messages=[f"Horario #{oid}: {message}" for oid,items in issues.items() for message in items]
    if messages: raise ValueError(' '.join(messages))
    return rows,grouped

@app.get('/admin/publicacion')
@login_required('admin')
def publication_preview():
    c=db();c.execute('BEGIN')
    try:
        if offer_locked(config()['period']) and not c.execute('SELECT 1 FROM options WHERE period=? AND published=0',(config()['period'],)).fetchone():
            return render_template('publication_preview.html',rows=[],blockmap={},error=None,published=True)
        rows=c.execute('SELECT * FROM options WHERE period=? ORDER BY course,day,start',(config()['period'],)).fetchall()
        grouped={o['id']:blocks(o) for o in rows}
        from matrilab.services.offer_validation import publication_issues
        issues=publication_issues(c,rows,grouped)
        summary=dict(courses=len({o['code'] for o in rows}),schedules=len(rows),capacity=15*len(rows),
                     rooms=sorted({f"{b['lab']} · {b['room']}" for bs in grouped.values() for b in bs if b['mode']=='Presencial'}),
                     modes=sorted({b['mode'] for bs in grouped.values() for b in bs}))
        error='Corrige los problemas señalados antes de publicar.' if any(issues.values()) else (None if rows else 'No hay horarios para publicar.')
        return render_template('publication_preview.html',rows=rows,blockmap=grouped,error=error,issues=issues,summary=summary)
    except ValueError as error:
        return render_template('publication_preview.html',rows=[],blockmap={},error=str(error))
    finally:
        c.rollback()

@app.post('/admin/publicar')
@login_required('admin')
def publish_offer():
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        period=config()['period']
        if request.form.get('confirm')!='si': raise ValueError('Confirma que revisaste la oferta antes de publicar.')
        if not c.execute('SELECT 1 FROM options WHERE period=? AND published=0',(period,)).fetchone():
            raise ValueError('No hay borradores pendientes de publicación.')
        validate_publication(c,period)
        c.execute("UPDATE options SET published=1,capacity=15,group_name=CASE WHEN trim(group_name)='' THEN 'Horario ' || id ELSE group_name END WHERE period=?",(period,))
        c.execute('INSERT INTO published_offers(period,published_at) VALUES(?,?) ON CONFLICT(period) DO UPDATE SET published_at=excluded.published_at',(period,stamp(now())))
        c.commit(); flash('Oferta publicada. Ahora puedes programar la inscripción.','success')
        return redirect(url_for('admin',view='periodos',paso='programar'))
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('admin',view='oferta'))
@app.post('/admin/importar')
@login_required('admin')
def upload():
    file=request.files.get('file')
    if not file or not file.filename.lower().endswith('.xlsx'): flash('Selecciona un archivo .xlsx.','error'); return redirect(url_for('admin',view='oferta'))
    try:
        c=db(); c.execute('BEGIN IMMEDIATE')
        payload=importador_para('schedule').preparar(file.stream,c,config()['period'])
        token=prepare_review(c,session['user_id'],'schedule',config()['period'],payload,now())
        c.commit()
        return redirect(url_for('import_review',token=token))
    except ValueError as e:
        if db().in_transaction: db().rollback()
        flash(str(e),'error')
    except Exception as e:
        if db().in_transaction: db().rollback()
        app.logger.warning('Error de importación: %s',e); flash('No se pudo leer el Excel. Revisa el formato y vuelve a intentarlo.','error')
    return redirect(url_for('admin',view='oferta',display='grid'))

@app.route('/admin/importaciones/<token>',methods=['GET','POST'])
@login_required('admin')
def import_review(token):
    c=db(); c.execute('BEGIN IMMEDIATE' if request.method=='POST' else 'BEGIN')
    try:
        if request.method=='POST' and request.form.get('action')=='cancel':
            c.execute('DELETE FROM import_reviews WHERE token=? AND owner=?',(token,session['user_id']))
            c.commit(); flash('Importación cancelada. Los datos se conservaron.','success')
            return redirect(url_for('admin',view='importacion'))
        review,payload=retrieve_review(c,token,session['user_id'],config()['period'],now())
        if review['kind']=='schedule' and offer_locked(review['period']):
            raise ValueError('La oferta publicada permanece bloqueada.')
        if request.method=='GET':
            return render_template('import_review.html',review=review,payload=payload)
        if request.form.get('confirm')!='si': raise ValueError('Confirma los cambios de la revisión.')
        importer=importador_para(review['kind'])
        if review['kind']=='students':
            if not payload['changes']: raise ValueError('El archivo no contiene filas válidas para aplicar.')
            for index,change in enumerate(payload['changes']):
                for key in ('surnames','names'):
                    value=CampoNombre(request.form.get(f'{key}_{index}',change['new'][key]))
                    change['new'][key]=value.valor
        importer.aplicar(c,payload,review['period'])
        target=importer.destino
        c.execute('DELETE FROM import_reviews WHERE token=?',(token,))
        c.commit(); flash('Importación confirmada. Revisa los datos antes de continuar.','success')
        return redirect(url_for('admin',view=target,display='table'))
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
        return redirect(url_for('admin',view='importacion'))
    finally:
        if c.in_transaction: c.rollback()
@app.route('/admin/opcion/<int:oid>',methods=['GET','POST'])
@login_required('admin')
def edit_option(oid):
    c=db(); o=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
    if not o: abort(404)
    if request.method=='GET' and c.execute("SELECT 1 FROM selections WHERE option_id=? AND status IN ('reserved','confirmed')",(oid,)).fetchone():
        flash('Este horario tiene reservas o matrículas activas y no se puede editar. Puedes agregar otro horario.','error'); return redirect(url_for('admin',view='oferta'))
    if request.method=='POST':
        try:
            series=o['series']; day=int(request.form['day']); capacity=15; start=o['start']; end=o['end']; period=request.form['period'].strip(); code=request.form['code'].strip().upper(); course=request.form['course'].strip(); group=o['group_name'] or f"Horario {oid}"; teacher=request.form['teacher'].strip() or 'Por asignar'; lab=request.form['lab'].strip(); room=request.form['room'].strip(); mode=request.form['mode']
            start=request.form.get('start',start).strip(); end=request.form.get('end',end).strip()
            if any(datetime.strptime(v,'%H:%M').strftime('%H:%M')!=v for v in (start,end)) or start>=end:
                raise ValueError('Usa horas HH:MM y un inicio anterior al fin.')
            if day not in range(1,8) or not all((period,code,course,group)) or mode not in ('Presencial','Virtual') or (mode=='Presencial' and not all((lab,room))):
                raise ValueError('Completa los datos del curso y su ubicación.')
            c.execute('BEGIN IMMEDIATE'); o=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
            if not o: raise ValueError('La opción ya no existe.')
            if o['period'] != config()['period'] or period != o['period']:
                raise ValueError('Edita horarios del semestre actual sin cambiar su semestre.')
            if c.execute("SELECT 1 FROM selections WHERE option_id=? AND status IN ('reserved','confirmed')",(oid,)).fetchone():
                raise ValueError('Este horario tiene reservas o matrículas activas y no se puede editar. Puedes agregar otro horario.')
            if request.form.get('publish'): raise ValueError('La oferta se publica completa desde Administración.')
            raw=o['raw'] or ''
            if 'Horario original:' not in raw:
                raw=f"Horario original: día {o['day']} {o['start']}–{o['end']}\n{raw}"
            c.execute('UPDATE options SET period=?,code=?,course=?,series=?,group_name=?,teacher=?,lab=?,room=?,day=?,start=?,end=?,mode=?,capacity=?,raw=? WHERE id=?',(period,code,course,series,group,teacher,lab,room,day,start,end,mode,capacity,raw,oid))
            from matrilab.services.offer_validation import publication_issues
            candidates=c.execute('SELECT * FROM options WHERE period=?',(period,)).fetchall()
            problems=publication_issues(c,candidates,{r['id']:blocks(r) for r in candidates})[oid]
            collisions=[p for p in problems if 'Conflicto' in p or 'se cruzan' in p]
            if collisions: raise ValueError(' '.join(collisions))
            c.execute('UPDATE options SET published=0 WHERE id=?',(oid,))
            c.commit(); flash('Horario guardado como borrador. Revisa y publica los cambios para que los estudiantes puedan seleccionarlo.','success')
            if problems: flash('Pendiente de revisión: '+' '.join(problems),'warning')
            return redirect(url_for('admin',view='oferta'))
        except (ValueError,KeyError) as e:
            if c.in_transaction: c.rollback()
            flash(str(e),'error')
    from matrilab.services.admin_views import build_view
    review=build_view(db(),o['period'],{})
    issues=next((row['issues'] for row in review['all_options'] if row['id']==o['id']),[])
    return render_template('edit.html',o=o,issues=issues)
@app.post('/admin/nueva')
@login_required('admin')
def new_option():
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        cur=c.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES(?,'','',0,'','','','',1,'','','Presencial',15,0)",(config()['period'],)); c.commit(); return redirect(url_for('edit_option',oid=cur.lastrowid))
    except ValueError as error:
        c.rollback(); flash(str(error),'error'); return redirect(url_for('admin',view='oferta'))
@app.post('/admin/opcion/<int:oid>/agrupar')
@login_required('admin')
def group_blocks(oid):
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        source_id=int(request.form.get('source',''))
        target=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
        source=c.execute('SELECT * FROM options WHERE id=?',(source_id,)).fetchone()
        if not target or not source or source_id==oid: raise ValueError('Elige dos opciones distintas.')
        if offer_locked(target['period']) or offer_locked(source['period']): raise ValueError('La oferta publicada no se puede modificar.')
        if any(target[key]!=source[key] for key in ('period','code','course','group_name')):
            raise ValueError('Para unir bloques deben coincidir semestre, curso, serie, grupo y cupo.')
        if c.execute('SELECT 1 FROM selections WHERE option_id IN (?,?) LIMIT 1',(source_id,oid)).fetchone():
            raise ValueError('Una opción tiene historial y no se puede agrupar.')
        for first in blocks(target):
            for second in blocks(source):
                if first['day']==second['day'] and first['start']<second['end'] and second['start']<first['end']:
                    raise ValueError('Los bloques de la misma opción no pueden cruzarse.')
        c.execute('INSERT INTO option_blocks(option_id,day,start,end,teacher,lab,room,mode,origin,raw) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (oid,source['day'],source['start'],source['end'],source['teacher'],source['lab'],source['room'],source['mode'],source['origin'],source['raw']))
        c.execute('UPDATE option_blocks SET option_id=? WHERE option_id=?',(oid,source_id))
        c.execute('DELETE FROM options WHERE id=?',(source_id,)); c.commit()
        flash('Bloques agrupados en una sola opción.','success')
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('admin',view='oferta'))
@app.post('/admin/bloque/<int:block_id>/separar')
@login_required('admin')
def split_block(block_id):
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        block=c.execute('SELECT * FROM option_blocks WHERE id=?',(block_id,)).fetchone()
        if not block: raise ValueError('El bloque ya no existe.')
        parent=c.execute('SELECT * FROM options WHERE id=?',(block['option_id'],)).fetchone()
        if not parent or offer_locked(parent['period']): raise ValueError('La oferta publicada no se puede modificar.')
        if c.execute('SELECT 1 FROM selections WHERE option_id=? LIMIT 1',(parent['id'],)).fetchone(): raise ValueError('La opción tiene historial y no se puede modificar.')
        c.execute('INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published,origin,raw) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)',
                  (parent['period'],parent['code'],parent['course'],parent['series'],parent['group_name'],block['teacher'],block['lab'],block['room'],block['day'],block['start'],block['end'],block['mode'],parent['capacity'],block['origin'],block['raw']))
        c.execute('DELETE FROM option_blocks WHERE id=?',(block_id,)); c.commit()
        flash('Bloque separado para su revisión.','success')
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('admin',view='oferta'))
@app.post('/admin/opcion/<int:oid>/descartar')
@login_required('admin')
def discard_option(oid):
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        option=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
        if not option: raise ValueError('La opción ya no existe.')
        if option['published']: raise ValueError('Un horario publicado no se puede descartar.')
        if c.execute('SELECT 1 FROM selections WHERE option_id=? LIMIT 1',(oid,)).fetchone(): raise ValueError('La opción tiene historial y no se puede descartar.')
        c.execute('DELETE FROM option_blocks WHERE option_id=?',(oid,))
        c.execute('DELETE FROM options WHERE id=?',(oid,)); c.commit()
        flash('Borrador descartado.','success')
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('admin',view='oferta'))
@app.post('/admin/horarios/eliminar')
@login_required('admin')
def delete_options():
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        period=config()['period']
        if request.form.get('period') != period:
            raise ValueError('El semestre cambió. Revisa de nuevo la oferta.')
        if offer_locked(period):
            raise ValueError('La oferta publicada no se puede modificar.')
        confirmed=request.form.get('confirm')=='si'
        if confirmed:
            ids={int(value) for value in request.form.get('ids','').split(',') if value}
        elif request.form.get('scope')=='all':
            ids={row['id'] for row in c.execute('SELECT id FROM options WHERE period=?',(period,))}
        else:
            ids={int(value) for value in request.form.getlist('selected')}
        if not ids:
            raise ValueError('Selecciona al menos un horario para eliminar.')
        rows=[dict(row) for row in c.execute('SELECT * FROM options WHERE period=? ORDER BY course,group_name,id',(period,)) if row['id'] in ids]
        if len(rows)!=len(ids) or any(row['published'] for row in rows):
            raise ValueError('La selección cambió o contiene horarios no editables. Revisa de nuevo.')
        if any(row['option_id'] in ids for row in c.execute('SELECT DISTINCT option_id FROM selections')):
            raise ValueError('Un horario tiene reservas o matrículas. No se eliminó ninguno.')
        if not confirmed:
            c.rollback()
            return render_template('delete_options.html',options=rows,ids=','.join(map(str,sorted(ids))),period=period)
        for oid in sorted(ids):
            c.execute('DELETE FROM option_blocks WHERE option_id=?',(oid,))
            c.execute('DELETE FROM duplicate_reviews WHERE first_id=? OR second_id=?',(oid,oid))
            c.execute('DELETE FROM options WHERE id=?',(oid,))
        c.commit()
        flash(f'Se eliminaron {len(ids)} horarios en borrador y sus bloques asociados.','success')
    except ValueError as error:
        c.rollback(); flash(str(error),'error')
    except BaseException:
        c.rollback(); raise
    return redirect(url_for('admin',view='oferta'))

@app.cli.command('init-db')
def init_command(): init_db(); print('Base de datos preparada.')
@app.cli.command('seed-demo')
def seed_command():
    import click
    from matrilab.db.seed import seed_demo
    init_db()
    password=click.prompt('Contraseña de demostración',hide_input=True,confirmation_prompt=True)
    seed_demo(db(),password,now())
    click.echo('Datos ficticios creados. Cuentas: DEMOADMIN y DEMO001. Revisa y publica los borradores desde Administración.')
@app.cli.command('expire-reservations')
def expire_command():
    expiration(); purge(backup_directory(),now()); print('Reservas vencidas y copias antiguas procesadas.')
def maintenance_once():
    with app.app_context():
        expiration()
        purge(backup_directory(),now())
@app.cli.command('cleanup-worker')
def cleanup_worker():
    import time
    print('Limpieza periódica iniciada; usa Ctrl+C para salir.')
    try:
        while True:
            try:
                expiration()
                purge(backup_directory(),now())
            except sqlite3.OperationalError:
                app.logger.exception('No se pudo limpiar reservas; se reintentará.')
            finally:
                close_db(None)
            time.sleep(30)
    except KeyboardInterrupt:
        print('Limpieza finalizada.')
@app.cli.command('recover-accounts')
def recover_command():
    import click
    backup=click.prompt('Ruta de copia protegida')
    destination=click.prompt('Ruta de base NUEVA en carpeta exclusiva de recuperación')
    result=recover_accounts(backup,destination,now())
    click.echo(f'Cuentas recuperadas en {result}. Sin horarios ni matrículas anteriores; fechas cerradas.')
@app.cli.command('create-admin')
def admin_command():
    import getpass
    init_db(); code=input('Código: ').strip(); name=input('Nombre: ').strip(); password=getpass.getpass('Contraseña (mínimo 8 caracteres): ')
    if not code or not name or len(password)<8: raise ValueError('Código, nombre y contraseña válida son obligatorios.')
    db().execute("INSERT INTO users(code,name,password,role) VALUES(?,?,?,'admin')",(code,name,generate_password_hash(password))); print('Administrativo creado.')
if __name__=='__main__':
    with app.app_context(): init_db()
    from matrilab.maintenance import start_maintenance
    stop,worker=start_maintenance(maintenance_once)
    try:
        app.run(debug=False)
    finally:
        stop.set(); worker.join(timeout=35)
