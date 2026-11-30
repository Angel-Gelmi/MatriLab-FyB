"""Migración incremental del esquema utilizado por la aplicación web."""
from pathlib import Path
import sqlite3
from matrilab.services.backups import snapshot


def execute_schema(conn, script):
    statement=''
    for line in script.splitlines(keepends=True):
        statement+=line
        if sqlite3.complete_statement(statement):
            conn.execute(statement)
            statement=''
    if statement.strip(): raise ValueError('Esquema SQL incompleto.')


def _initialize_base(conn, database, instant):
    tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'runtime_versions' in tables:
        version=conn.execute('SELECT max(version) FROM runtime_versions').fetchone()[0] or 0
        if version>3: raise ValueError('La base requiere una versión más reciente de la aplicación.')
        if version>=1: return
    conn.execute('BEGIN IMMEDIATE')
    try:
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'runtime_versions' in tables:
            version=conn.execute('SELECT max(version) FROM runtime_versions').fetchone()[0] or 0
            if version==1:
                conn.commit(); return
            raise ValueError('Versión del esquema no reconocida.')
        if tables:
            snapshot(database,Path(database).resolve().parent/'protected-backups',instant)
            if conn.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or conn.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('La base existente tiene inconsistencias. Se conservó una copia; no se modificó.')
        execute_schema(conn,Path(__file__).with_name('runtime_schema.sql').read_text(encoding='utf-8'))
        validate_live_data(conn)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS one_open_cart ON carts(user_id,period) WHERE status=\'open\'')
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_live_selection ON selections(user_id,option_id) WHERE status IN ('reserved','confirmed')")
        conn.execute('CREATE TABLE IF NOT EXISTS lab_limits(lab TEXT NOT NULL, room TEXT NOT NULL, capacity INTEGER NOT NULL CHECK(capacity>0), PRIMARY KEY(lab,room))')
        conn.execute('CREATE TABLE runtime_versions(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)')
        conn.execute('INSERT INTO runtime_versions VALUES(1,?)',(instant.isoformat(),))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def initialize(conn, database, instant):
    existing_version=bool(conn.execute("SELECT 1 FROM sqlite_master WHERE name='runtime_versions'").fetchone())
    _initialize_base(conn, database, instant)
    conn.execute('BEGIN IMMEDIATE')
    try:
        version=conn.execute('SELECT max(version) FROM runtime_versions').fetchone()[0]
        if version < 2:
            if existing_version:
                snapshot(database,Path(database).resolve().parent/'protected-backups',instant)
            conn.execute('''CREATE TABLE import_reviews(
                token TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
                kind TEXT NOT NULL CHECK(kind IN ('schedule','students')), period TEXT NOT NULL,
                payload TEXT NOT NULL, fingerprint TEXT NOT NULL, expires TEXT NOT NULL)''')
            conn.execute('INSERT INTO runtime_versions VALUES(2,?)',(instant.isoformat(),))
        if version < 3:
            if existing_version and version==2:
                snapshot(database,Path(database).resolve().parent/'protected-backups',instant)
            conn.execute('CREATE TABLE student_contacts(user_id INTEGER PRIMARY KEY REFERENCES users(id), email TEXT NOT NULL DEFAULT \'\', full_name TEXT NOT NULL DEFAULT \'\')')
            conn.execute('INSERT INTO runtime_versions VALUES(3,?)',(instant.isoformat(),))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def validate_live_data(conn):
    """Rechaza ambigüedades sin decidir qué matrícula debe perderse."""
    courses = set()
    occupied = {}
    for row in conn.execute("""SELECT s.user_id,s.option_id,s.status,s.cart_id,
            o.period,o.code,o.capacity,o.published,
            c.user_id AS owner,c.period AS cart_period,c.status AS cart_status
        FROM selections s JOIN options o ON o.id=s.option_id
        LEFT JOIN carts c ON c.id=s.cart_id
        WHERE s.status IN ('reserved','confirmed')"""):
        key = (row['user_id'], row['period'], row['code'].strip().casefold())
        if key in courses:
            raise ValueError('La base contiene matrículas duplicadas de un curso; requiere revisión antes de migrar.')
        courses.add(key)
        occupied[row['option_id']] = occupied.get(row['option_id'], 0) + 1
        if not row['published'] or occupied[row['option_id']] > row['capacity']:
            raise ValueError('La base contiene matrículas sin oferta publicada o sobrecupo; requiere revisión antes de migrar.')
        if row['status'] == 'reserved' and (
            row['owner'] != row['user_id'] or row['cart_period'] != row['period']
            or row['cart_status'] != 'open'
        ):
            raise ValueError('La base contiene reservas sin un carrito propio abierto; requiere revisión antes de migrar.')
