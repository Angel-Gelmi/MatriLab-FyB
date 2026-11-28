import sqlite3

import pytest

from matrilab.db.connection import connect, immediate_transaction


def test_conexion_aplica_claves_foraneas_en_cada_conexion(tmp_path):
    ruta = tmp_path / "test.sqlite"
    with connect(ruta) as primero:
        primero.execute("CREATE TABLE padre(id INTEGER PRIMARY KEY)")
        primero.execute("CREATE TABLE hijo(padre INTEGER REFERENCES padre(id))")
    with connect(ruta) as segundo:
        assert segundo.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError):
            segundo.execute("INSERT INTO hijo VALUES(99)")


def test_transaccion_revierte_ante_error(tmp_path):
    with connect(tmp_path / "test.sqlite") as conn:
        conn.execute("CREATE TABLE prueba(valor INTEGER)")
        with pytest.raises(RuntimeError):
            with immediate_transaction(conn):
                conn.execute("INSERT INTO prueba VALUES(1)")
                raise RuntimeError("Fallo simulado")
        assert conn.execute("SELECT COUNT(*) FROM prueba").fetchone()[0] == 0


def test_transaccion_confirma_al_terminar(tmp_path):
    ruta = tmp_path / "test.sqlite"
    with connect(ruta) as conn:
        conn.execute("CREATE TABLE prueba(valor INTEGER)")
        with immediate_transaction(conn):
            conn.execute("INSERT INTO prueba VALUES(1)")
    with connect(ruta) as otro:
        assert otro.execute("SELECT valor FROM prueba").fetchone()[0] == 1
