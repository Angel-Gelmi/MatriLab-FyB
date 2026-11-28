import pytest

from matrilab.db.connection import connect
from matrilab.db.migrations import migrate


def crear_cuenta(path):
    with connect(path) as conn:
        conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','student')))")
        conn.execute("INSERT INTO users(code, name, password, role) VALUES('00001', 'Prueba', 'hash-de-prueba', 'student')")


def agregar_perfil(conn):
    conn.execute("ALTER TABLE users ADD COLUMN phone TEXT")


def test_migracion_conserva_cuenta_y_crea_copia(tmp_path):
    path = tmp_path / "prueba.sqlite"
    backup = tmp_path / "previo.sqlite"
    crear_cuenta(path)
    migrate(path, backup, [(1, agregar_perfil)])
    with connect(path) as conn, connect(backup) as previous:
        assert tuple(conn.execute("SELECT code, password FROM users").fetchone()) == ("00001", "hash-de-prueba")
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert len(previous.execute("PRAGMA table_info(users)").fetchall()) == 5


def test_migracion_revierte_todos_los_pasos_si_falla(tmp_path):
    path = tmp_path / "prueba.sqlite"
    crear_cuenta(path)

    def fallar(conn):
        conn.execute("CREATE TABLE incompleta(id INTEGER)")
        raise ValueError("Datos ambiguos")

    with pytest.raises(ValueError, match="Datos ambiguos"):
        migrate(path, tmp_path / "previo.sqlite", [(1, agregar_perfil), (2, fallar)])
    with connect(path) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 0
        assert len(conn.execute("PRAGMA table_info(users)").fetchall()) == 5
        assert conn.execute("SELECT password FROM users").fetchone()[0] == "hash-de-prueba"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='incompleta'").fetchone()


def test_migracion_no_sobrescribe_copia_existente(tmp_path):
    path = tmp_path / "prueba.sqlite"
    backup = tmp_path / "previo.sqlite"
    crear_cuenta(path)
    backup.write_bytes(b"conservar")
    with pytest.raises(FileExistsError):
        migrate(path, backup, [(1, agregar_perfil)])
    assert backup.read_bytes() == b"conservar"
