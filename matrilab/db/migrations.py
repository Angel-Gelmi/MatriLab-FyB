"""Ejecutor de migraciones SQLite, sin aplicarlas automáticamente al prototipo."""

from pathlib import Path
import os
from contextlib import closing

from matrilab.db.connection import connect, immediate_transaction


def migrate(database, backup, steps):
    """Respalda primero y aplica una secuencia versionada como una transacción.

    Cada paso es una pareja (versión entera, callable(conexión)). El operador debe
    detener los demás escritores antes de ejecutar la migración.
    """
    database = Path(database).resolve()
    backup = Path(backup).resolve()
    if database == backup:
        raise ValueError("La copia debe tener una ruta distinta de la base original.")
    if not database.is_file():
        raise FileNotFoundError(database)
    versions = [version for version, _ in steps]
    if versions != list(range(1, len(versions) + 1)):
        raise ValueError("Las versiones deben ser consecutivas desde 1.")
    descriptor = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    try:
        with closing(connect(database)) as source, closing(connect(backup)) as target:
            source.backup(target)
    except BaseException:
        backup.unlink(missing_ok=True)
        raise

    with closing(connect(database)) as conn:
        with immediate_transaction(conn):
            current = conn.execute("PRAGMA user_version").fetchone()[0]
            if current > len(steps):
                raise ValueError("La base utiliza una versión más reciente.")
            for version, step in steps:
                if version > current:
                    step(conn)
                    conn.execute(f"PRAGMA user_version={version}")
