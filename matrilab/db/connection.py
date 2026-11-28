"""Conexiones y transacciones SQLite para una sola instalación."""

import sqlite3
from contextlib import contextmanager


def connect(path, timeout=30):
    """Abre una conexión independiente con integridad referencial habilitada."""
    conn = sqlite3.connect(path, timeout=timeout, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(f"PRAGMA busy_timeout={int(timeout * 1000)}")
    return conn


@contextmanager
def immediate_transaction(conn):
    """Serializa la escritura y revierte toda la operación ante un fallo."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
