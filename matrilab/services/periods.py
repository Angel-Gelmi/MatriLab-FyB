"""Transición explícita del semestre, conservando cuentas y contraseñas."""
from matrilab.services.backups import snapshot


def clear_academic_data(conn):
    conn.execute('PRAGMA secure_delete=ON')
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table in ('import_reviews', 'duplicate_reviews', 'selections', 'carts', 'option_blocks', 'options', 'published_offers'):
        if table in tables:
            conn.execute(f'DELETE FROM {table}')


def transition(conn, database, directory, expected, new_period, instant):
    new_period = new_period.strip()
    if not new_period or len(new_period) > 40 or new_period == expected:
        raise ValueError('Indica un semestre nuevo, de hasta 40 caracteres.')
    conn.execute('BEGIN IMMEDIATE')
    try:
        current = conn.execute('SELECT period FROM settings WHERE id=1').fetchone()[0]
        if current != expected:
            raise ValueError('El semestre cambió; revisa nuevamente antes de continuar.')
        backup = snapshot(database, directory, instant)
        clear_academic_data(conn)
        conn.execute('UPDATE settings SET period=?,enroll_start=NULL,enroll_end=NULL,change_start=NULL,change_end=NULL WHERE id=1', (new_period,))
        conn.commit()
        return backup
    except BaseException:
        conn.rollback()
        raise
