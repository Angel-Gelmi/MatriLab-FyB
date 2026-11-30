"""Contratos de persistencia y su implementación para la base existente."""
from abc import ABC, abstractmethod
from contextlib import contextmanager

from matrilab.services.expiration import expire


class RepositorioLectura(ABC):
    @abstractmethod
    def uno(self, sql, parametros=()):
        """Devuelve un registro o None."""

    @abstractmethod
    def todos(self, sql, parametros=()):
        """Devuelve los registros de una consulta."""


class RepositorioEscritura(ABC):
    @abstractmethod
    def ejecutar(self, sql, parametros=()):
        """Ejecuta una escritura y devuelve su cursor."""

    @abstractmethod
    def transaccion(self):
        """Contexto atómico de escritura."""

    @abstractmethod
    def vencer(self, instante, cierre):
        """Libera reservas y revisiones vencidas dentro de la transacción."""


class RepositorioSQLite(RepositorioLectura, RepositorioEscritura):
    """Herencia múltiple de contratos complementarios, con una sola conexión.

    La conexión pertenece a la solicitud. No se cierra ni se comparte entre
    hilos desde el repositorio. Los servicios no acceden a ella directamente.
    """
    def __init__(self, conexion):
        self._conexion = conexion

    def uno(self, sql, parametros=()):
        return self._conexion.execute(sql, parametros).fetchone()

    def todos(self, sql, parametros=()):
        return self._conexion.execute(sql, parametros).fetchall()

    def ejecutar(self, sql, parametros=()):
        return self._conexion.execute(sql, parametros)

    @contextmanager
    def transaccion(self):
        self._conexion.execute('BEGIN IMMEDIATE')
        try:
            yield self
        except BaseException:
            self._conexion.rollback()
            raise
        else:
            self._conexion.commit()
        finally:
            # También revierte si commit falla; nunca cierra la conexión ajena.
            if self._conexion.in_transaction:
                self._conexion.rollback()

    def vencer(self, instante, cierre):
        expire(self._conexion, instante, cierre)
