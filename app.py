import os, sqlite3, secrets, functools
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort
from werkzeug.security import generate_password_hash, check_password_hash
from importer import leer_excel
from matrilab.db.connection import connect

app = Flask(__name__, instance_relative_config=True)
app.config.update(SECRET_KEY=os.environ.get('MATRILAB_SECRET', secrets.token_hex(32)), DATABASE=os.environ.get('MATRILAB_DB', os.path.join(app.instance_path, 'matrilab.sqlite')), MAX_CONTENT_LENGTH=10*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
os.makedirs(app.instance_path, exist_ok=True)
DAYS=['','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']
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
    db().executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','student')));
    CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY CHECK(id=1), period TEXT NOT NULL, enroll_start TEXT, enroll_end TEXT, change_start TEXT, change_end TEXT);
    INSERT OR IGNORE INTO settings(id,period) VALUES(1,'2026-I');
    CREATE TABLE IF NOT EXISTS options(id INTEGER PRIMARY KEY, period TEXT NOT NULL, code TEXT NOT NULL, course TEXT NOT NULL, series INTEGER NOT NULL, group_name TEXT NOT NULL, teacher TEXT NOT NULL, lab TEXT NOT NULL, room TEXT NOT NULL, day INTEGER NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, mode TEXT NOT NULL, capacity INTEGER NOT NULL, published INTEGER NOT NULL DEFAULT 0, origin TEXT, raw TEXT);
    CREATE TABLE IF NOT EXISTS carts(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), period TEXT NOT NULL, expires TEXT NOT NULL, status TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS selections(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), option_id INTEGER NOT NULL REFERENCES options(id), cart_id INTEGER REFERENCES carts(id), status TEXT NOT NULL, created TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS selections_option ON selections(option_id,status);
    ''')
def config(): return db().execute('SELECT * FROM settings WHERE id=1').fetchone()
def active(start,end):
    return bool(start and end and start <= stamp(now()) < end)
def expiration():
    db().execute("UPDATE selections SET status='expired' WHERE status='reserved' AND cart_id IN (SELECT id FROM carts WHERE status='open' AND (expires<=? OR ? IS NULL OR ?<=?))", (stamp(now()),config()['enroll_end'],config()['enroll_end'],stamp(now())))
    db().execute("UPDATE carts SET status='expired' WHERE status='open' AND (expires<=? OR ? IS NULL OR ?<=?)",(stamp(now()),config()['enroll_end'],config()['enroll_end'],stamp(now())))
def login_required(role=None):
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*args,**kwargs):
            if not session.get('user_id'): return redirect(url_for('login'))
            if role and session.get('role') != role: abort(403)
            return fn(*args,**kwargs)
        return inner
    return wrap
@app.before_request
def csrf():
    if request.method=='POST' and (not session.get('csrf') or not secrets.compare_digest(session['csrf'],request.form.get('csrf',''))): abort(400)
@app.context_processor
def globals_():
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(24)
    return dict(csrf=session['csrf'],days=DAYS, settings=config())
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute('SELECT * FROM users WHERE code=?',(request.form.get('code','').strip(),)).fetchone()
        if u and check_password_hash(u['password'],request.form.get('password','')):
            session.clear(); session.update(user_id=u['id'],role=u['role'],name=u['name'],csrf=secrets.token_urlsafe(24)); return redirect(url_for('home'))
        flash('Código o contraseña incorrectos.','error')
    return render_template('login.html')
@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.get('/')
@login_required()
def home(): return redirect(url_for('admin' if session['role']=='admin' else 'student'))
def options():
    return db().execute("SELECT o.*, o.capacity-(SELECT count(*) FROM selections s WHERE s.option_id=o.id AND s.status IN ('reserved','confirmed')) AS available FROM options o WHERE o.period=? AND o.published=1 ORDER BY series,course,day,start",(config()['period'],)).fetchall()
def mine():
    return db().execute("SELECT s.id sid,s.status,o.* FROM selections s JOIN options o ON o.id=s.option_id WHERE s.user_id=? AND o.period=? AND s.status IN ('reserved','confirmed') ORDER BY o.day,o.start",(session['user_id'],config()['period'])).fetchall()
@app.get('/estudiante')
@login_required('student')
def student():
    expiration(); serie=request.args.get('serie','200'); todas=options(); escogidas=mine(); cart=db().execute("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open' ORDER BY id DESC LIMIT 1",(session['user_id'],config()['period'])).fetchone()
    alternatives={}
    for selected in escogidas:
        choices=[]
        for o in todas:
            if o['code'] != selected['code'] or o['id'] == selected['id'] or o['available'] <= 0: continue
            try: check_choice(o,selected['sid']); choices.append(o)
            except ValueError: pass
        alternatives[selected['sid']]=choices
    available=[o for o in todas if str(o['series'])==serie and o['available']>0]
    conflicts={}
    for o in available:
        try: check_choice(o)
        except ValueError as error:
            choices=[]
            for candidate in todas:
                if candidate['id']==o['id'] or candidate['code']!=o['code'] or candidate['available']<=0: continue
                try: check_choice(candidate); choices.append(candidate)
                except ValueError: pass
            conflicts[o['id']]={'message':str(error),'alternatives':choices}
    return render_template('student.html',options=available,mine=escogidas,serie=serie,cart=cart,alternatives=alternatives,conflicts=conflicts,open_enroll=active(config()['enroll_start'],config()['enroll_end']),open_change=active(config()['change_start'],config()['change_end']))
def check_choice(option,exclude=None):
    if not option or option['period']!=config()['period'] or not option['published']: raise ValueError('La opción no está disponible.')
    occupied=db().execute("SELECT count(*) FROM selections WHERE option_id=? AND status IN ('reserved','confirmed')",(option['id'],)).fetchone()[0]
    if occupied>=option['capacity']: raise ValueError('El grupo ya no tiene vacantes.')
    for x in mine():
        if x['sid']==exclude: continue
        if x['code']==option['code']: raise ValueError('Ya seleccionaste este curso.')
        if x['day']==option['day'] and x['start']<option['end'] and option['start']<x['end']: raise ValueError('Este horario se cruza con '+x['course']+'.')
@app.post('/agregar/<int:oid>')
@login_required('student')
def add(oid):
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        expiration(); cfg=config(); changing=active(cfg['change_start'],cfg['change_end'])
        if not active(cfg['enroll_start'],cfg['enroll_end']) and not changing: raise ValueError('La matrícula y la rectificación están cerradas.')
        o=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone(); check_choice(o)
        if changing and not active(cfg['enroll_start'],cfg['enroll_end']):
            c.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(?,?,'confirmed',?)",(session['user_id'],oid,stamp(now())))
        else:
            cart=c.execute("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open'",(session['user_id'],cfg['period'])).fetchone()
            if not cart:
                cur=c.execute("INSERT INTO carts(user_id,period,expires,status) VALUES(?,?,?,'open')",(session['user_id'],cfg['period'],stamp(now()+timedelta(hours=3)))); cart_id=cur.lastrowid
            else: cart_id=cart['id']
            c.execute("INSERT INTO selections(user_id,option_id,cart_id,status,created) VALUES(?,?,?,'reserved',?)",(session['user_id'],oid,cart_id,stamp(now())))
        c.commit(); flash('Opción agregada.','success')
    except ValueError as e: c.rollback(); flash(str(e),'error')
    return redirect(url_for('student',serie=request.form.get('serie','200')))
@app.post('/quitar/<int:sid>')
@login_required('student')
def remove(sid):
    c=db(); c.execute('BEGIN IMMEDIATE'); expiration(); s=c.execute("SELECT s.*,o.period FROM selections s JOIN options o ON o.id=s.option_id WHERE s.id=? AND s.user_id=?",(sid,session['user_id'])).fetchone()
    if s and s['period']==config()['period'] and ((s['status']=='reserved' and active(config()['enroll_start'],config()['enroll_end'])) or (s['status']=='confirmed' and active(config()['change_start'],config()['change_end']))):
        c.execute("UPDATE selections SET status='removed' WHERE id=?",(sid,)); flash('Se liberó la vacante.','success')
        if s['cart_id'] and not c.execute("SELECT 1 FROM selections WHERE cart_id=? AND status='reserved'",(s['cart_id'],)).fetchone(): c.execute("UPDATE carts SET status='cancelled' WHERE id=?",(s['cart_id'],))
    else: flash('No se puede quitar esta opción en este momento.','error')
    c.commit(); return redirect(url_for('student'))
@app.post('/confirmar')
@login_required('student')
def confirm():
    c=db(); c.execute('BEGIN IMMEDIATE'); expiration()
    cart=c.execute("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open'",(session['user_id'],config()['period'])).fetchone()
    if cart and active(config()['enroll_start'],config()['enroll_end']):
        c.execute("UPDATE selections SET status='confirmed' WHERE cart_id=? AND status='reserved'",(cart['id'],)); c.execute("UPDATE carts SET status='confirmed' WHERE id=?",(cart['id'],)); flash('Matrícula confirmada.','success')
    else: flash('No hay reservas vigentes o la matrícula está cerrada.','error')
    c.commit(); return redirect(url_for('student'))
@app.post('/cambiar/<int:sid>/<int:oid>')
@login_required('student')
def change(sid,oid):
    c=db(); c.execute('BEGIN IMMEDIATE')
    try:
        if not active(config()['change_start'],config()['change_end']): raise ValueError('La rectificación está cerrada.')
        old=c.execute("SELECT s.*,o.code,o.period FROM selections s JOIN options o ON o.id=s.option_id WHERE s.id=? AND s.user_id=? AND s.status='confirmed'",(sid,session['user_id'])).fetchone(); new=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
        if not old or old['period']!=config()['period'] or not new or old['code']!=new['code'] or old['option_id']==oid: raise ValueError('Elige otro horario del mismo curso.')
        check_choice(new,sid); c.execute("UPDATE selections SET status='changed' WHERE id=?",(sid,)); c.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(?,?,'confirmed',?)",(session['user_id'],oid,stamp(now()))); c.commit(); flash('Cambio confirmado.','success')
    except ValueError as e: c.rollback(); flash(str(e),'error')
    return redirect(url_for('student'))
@app.get('/admin')
@login_required('admin')
def admin():
    expiration(); return render_template('admin.html',options=db().execute('SELECT * FROM options WHERE period=? ORDER BY published,series,course,day,start',(config()['period'],)).fetchall(),users=db().execute('SELECT id,code,name,role FROM users ORDER BY name').fetchall())
@app.post('/admin/fechas')
@login_required('admin')
def dates():
    try:
        def parse(k):
            v=request.form.get(k,'').strip()
            return stamp(datetime.fromisoformat(v).replace(tzinfo=ZoneInfo('America/Lima'))) if v else None
        vals=[parse(k) for k in ('enroll_start','enroll_end','change_start','change_end')]
        if any(bool(vals[i]) != bool(vals[i+1]) or (vals[i] and vals[i]>=vals[i+1]) for i in (0,2)): raise ValueError('Cada período necesita inicio y fin en orden.')
        period=request.form['period'].strip()
        if not period: raise ValueError('Indica el semestre.')
        db().execute('UPDATE settings SET period=?,enroll_start=?,enroll_end=?,change_start=?,change_end=? WHERE id=1',(period,*vals)); flash('Fechas actualizadas.','success')
    except ValueError as e: flash(str(e),'error')
    return redirect(url_for('admin'))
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
    return redirect(url_for('admin'))
@app.post('/admin/importar')
@login_required('admin')
def upload():
    file=request.files.get('file')
    if not file or not file.filename.lower().endswith('.xlsx'): flash('Selecciona un archivo .xlsx.','error'); return redirect(url_for('admin'))
    try:
        rows=leer_excel(file.stream)
        if not rows: raise ValueError('No se encontraron bloques compatibles.')
        c=db(); c.execute('BEGIN IMMEDIATE')
        for r in rows:
            c.execute('INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published,origin,raw) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)',(r['periodo'] or config()['period'],r['codigo'],r['curso'],0,r['grupo'],r['docente'],r['laboratorio'],r['aula'],r['dia'],r['inicio'],r['fin'],r['modalidad'],0,r['origen'],r['detalle']))
        c.commit(); flash(f'{len(rows)} bloques importados como borradores. Revisa cada uno antes de publicar.','success')
    except Exception as e:
        if db().in_transaction: db().rollback()
        app.logger.warning('Error de importación: %s',e); flash('No se pudo leer el Excel. Revisa el formato y vuelve a intentarlo.','error')
    return redirect(url_for('admin'))
@app.route('/admin/opcion/<int:oid>',methods=['GET','POST'])
@login_required('admin')
def edit_option(oid):
    c=db(); o=c.execute('SELECT * FROM options WHERE id=?',(oid,)).fetchone()
    if not o: abort(404)
    if request.method=='POST':
        try:
            series=int(request.form['series']); day=int(request.form['day']); capacity=int(request.form['capacity']); start=request.form['start']; end=request.form['end']; period=request.form['period'].strip(); code=request.form['code'].strip().upper(); course=request.form['course'].strip(); group=request.form['group_name'].strip(); teacher=request.form['teacher'].strip() or 'Por asignar'; lab=request.form['lab'].strip(); room=request.form['room'].strip(); mode=request.form['mode']
            if series not in (100,200,300,400,500) or day not in range(1,8) or capacity<1 or not all((period,code,course,group,lab,room)) or mode not in ('Presencial','Virtual') or not start or not end or start>=end: raise ValueError('Revisa los campos, la serie, el cupo y las horas.')
            c.execute('BEGIN IMMEDIATE'); occupied=c.execute("SELECT count(*) FROM selections WHERE option_id=? AND status IN ('reserved','confirmed')",(oid,)).fetchone()[0]
            if occupied and (capacity<occupied or any((o['period']!=period,o['code']!=code,o['day']!=day,o['start']!=start,o['end']!=end,o['group_name']!=group,o['lab']!=lab,o['room']!=room,o['mode']!=mode,not request.form.get('publish')))): raise ValueError('La opción tiene reservas o matrículas; no se puede alterar su identidad, horario, ubicación o publicación, ni reducir el cupo por debajo de los ocupados.')
            if request.form.get('publish'):
                overlaps=c.execute("SELECT * FROM options WHERE id<>? AND period=? AND published=1 AND day=? AND start<? AND ?<end",(oid,period,day,end,start)).fetchall()
                for other in overlaps:
                    same_room=mode=='Presencial' and other['mode']=='Presencial' and room.casefold()==other['room'].casefold()
                    same_teacher=teacher.casefold() not in ('por asignar','') and teacher.casefold()==other['teacher'].casefold()
                    if same_room or same_teacher: raise ValueError('Conflicto de aula o docente con '+other['code']+' '+other['course']+'. Revisa el horario antes de publicar.')
            if request.form.get('publish'):
                others=c.execute("SELECT * FROM options WHERE id<>? AND period=? AND day=? AND published=1 AND start<? AND end>?",(oid,period,day,end,start)).fetchall()
                for other in others:
                    if mode == 'Presencial' and other['mode'] == 'Presencial' and other['room'].casefold() == room.casefold(): raise ValueError('El aula ya est? ocupada en ese horario.')
                    if teacher.casefold() != 'por asignar' and teacher.casefold() == other['teacher'].casefold(): raise ValueError('El docente ya tiene una clase en ese horario.')
            c.execute('UPDATE options SET period=?,code=?,course=?,series=?,group_name=?,teacher=?,lab=?,room=?,day=?,start=?,end=?,mode=?,capacity=?,published=? WHERE id=?',(period,code,course,series,group,teacher,lab,room,day,start,end,mode,capacity,1 if request.form.get('publish') else 0,oid)); c.commit(); flash('Opción guardada.','success'); return redirect(url_for('admin'))
        except (ValueError,KeyError) as e:
            if c.in_transaction: c.rollback()
            flash(str(e),'error')
    return render_template('edit.html',o=o)
@app.post('/admin/nueva')
@login_required('admin')
def new_option():
    cur=db().execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES(?,'','',0,'','','','',1,'','','Presencial',0,0)",(config()['period'],)); return redirect(url_for('edit_option',oid=cur.lastrowid))
@app.cli.command('init-db')
def init_command(): init_db(); print('Base de datos preparada.')
@app.cli.command('create-admin')
def admin_command():
    import getpass
    init_db(); code=input('Código: ').strip(); name=input('Nombre: ').strip(); password=getpass.getpass('Contraseña (mínimo 8 caracteres): ')
    if not code or not name or len(password)<8: raise ValueError('Código, nombre y contraseña válida son obligatorios.')
    db().execute("INSERT INTO users(code,name,password,role) VALUES(?,?,?,'admin')",(code,name,generate_password_hash(password))); print('Administrativo creado.')
if __name__=='__main__':
    with app.app_context(): init_db()
    app.run(debug=False)
