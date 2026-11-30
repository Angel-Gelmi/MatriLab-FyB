"""Revisiones privadas en servidor; nunca aplicar un estado desactualizado."""
import hashlib
import json
import secrets
from datetime import timedelta


def fingerprint(conn, kind, period):
    queries = [
        ('SELECT * FROM options WHERE period=? ORDER BY id', (period,)),
        ('SELECT b.* FROM option_blocks b JOIN options o ON o.id=b.option_id WHERE o.period=? ORDER BY b.id', (period,)),
    ] if kind == 'schedule' else [
        ('SELECT u.id,u.code,u.name,u.role,p.surnames,p.names,p.phone,c.email,c.full_name FROM users u LEFT JOIN student_profiles p ON p.user_id=u.id LEFT JOIN student_contacts c ON c.user_id=u.id ORDER BY u.id', ())
    ]
    data = [[dict(r) for r in conn.execute(sql, args)] for sql, args in queries]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def prepare(conn, owner, kind, period, payload, instant):
    token = secrets.token_urlsafe(32)
    conn.execute('DELETE FROM import_reviews WHERE expires<=?', (instant.isoformat(),))
    conn.execute('INSERT INTO import_reviews VALUES(?,?,?,?,?,?,?)',
                 (token, owner, kind, period, json.dumps(payload, ensure_ascii=False),
                  fingerprint(conn, kind, period), (instant + timedelta(hours=3)).isoformat()))
    return token


def retrieve(conn, token, owner, period, instant):
    row = conn.execute('SELECT * FROM import_reviews WHERE token=? AND owner=?', (token, owner)).fetchone()
    if not row or row['expires'] <= instant.isoformat() or row['period'] != period:
        raise ValueError('La revisión venció o cambió el semestre. Vuelve a seleccionar el Excel.')
    if row['fingerprint'] != fingerprint(conn, row['kind'], period):
        raise ValueError('Los datos cambiaron después de la revisión. Importa nuevamente para revisar los cambios actuales.')
    return row, json.loads(row['payload'])
