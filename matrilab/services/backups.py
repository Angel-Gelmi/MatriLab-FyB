"""Copias locales protegidas con retención limitada y recuperación aislada."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import re
import sqlite3
import subprocess
from uuid import uuid4

PATTERN = re.compile(r'period-(\d{8}T\d{12}Z)-[0-9a-f]{32}\.sqlite')


def protect(directory):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    if os.name == 'nt':
        sid = subprocess.check_output(
            ['powershell', '-NoProfile', '-Command', '[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value'],
            text=True, creationflags=subprocess.CREATE_NO_WINDOW).strip()
        subprocess.run(['icacls', str(directory), '/inheritance:r', '/grant:r',
                        f'*{sid}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F'],
                       check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        directory.chmod(0o700)
    return directory


def created_at(path):
    match = PATTERN.fullmatch(Path(path).name)
    if not match:
        raise ValueError('Nombre de copia no reconocido.')
    return datetime.strptime(match[1], '%Y%m%dT%H%M%S%fZ').replace(tzinfo=timezone.utc)


def snapshot(database, directory, instant):
    """El llamador mantiene BEGIN IMMEDIATE para impedir escrituras concurrentes."""
    directory = protect(directory)
    target = directory / f"period-{instant.astimezone(timezone.utc):%Y%m%dT%H%M%S%fZ}-{uuid4().hex}.sqlite"
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(target)) as dest:
            source.backup(dest)
            if dest.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise ValueError('No se pudo verificar la copia.')
        return target
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def purge(directory, instant):
    removed = 0
    for path in Path(directory).glob('period-*.sqlite'):
        if path.is_symlink() or not PATTERN.fullmatch(path.name):
            continue
        if instant >= created_at(path) + timedelta(days=7):
            path.unlink()
            removed += 1
    return removed


def recover_accounts(backup, destination, instant):
    """Recupera en una base NUEVA sin reexponer la oferta o matrículas eliminadas."""
    backup, destination = Path(backup).resolve(), Path(destination).resolve()
    if instant >= created_at(backup) + timedelta(days=7):
        raise ValueError('La copia ya cumplió sus siete días de retención.')
    if destination.parent.exists():
        raise ValueError('Usa una carpeta nueva y exclusiva para recuperar las cuentas.')
    protect(destination.parent)
    fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(f'{backup.as_uri()}?mode=ro', uri=True)) as source, closing(sqlite3.connect(destination)) as conn:
            source.backup(conn)
            conn.execute('PRAGMA secure_delete=ON')
            from matrilab.services.periods import clear_academic_data
            clear_academic_data(conn)
            conn.execute("UPDATE settings SET period='RECUPERACION',enroll_start=NULL,enroll_end=NULL,change_start=NULL,change_end=NULL")
            conn.commit()
            conn.execute('VACUUM')
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination
