"""Exportación local de franjas publicadas; no reemplaza la base de matrícula.

JSON es texto UTF-8. Pickle se limita a una representación de datos primitivos:
no admite clases, funciones ni referencias persistentes al leer. No hay ruta web
para cargar pickle y la lectura nunca modifica SQLite.
"""
from abc import ABC, abstractmethod
from io import BytesIO
import argparse
import json
import pickle
from pathlib import Path
import re
import sqlite3

from matrilab.domain import Agenda, Horario

MAX_BYTES = 5 * 1024 * 1024
MAX_BLOQUES = 10000


class SerializadorAgenda(ABC):
    """Contrato común para dos formatos con el mismo modelo de datos."""
    @abstractmethod
    def codificar(self, datos):
        """Devuelve bytes serializados."""

    @abstractmethod
    def decodificar(self, contenido):
        """Devuelve datos para validar; no crea clases del archivo."""


class SerializadorJSON(SerializadorAgenda):
    def codificar(self, datos):
        return json.dumps(datos, ensure_ascii=False, indent=2).encode('utf-8')

    def decodificar(self, contenido):
        return json.loads(contenido.decode('utf-8'))


class LectorPickleDatos(pickle.Unpickler):
    def find_class(self, modulo, nombre):
        raise pickle.UnpicklingError('El archivo no puede referenciar clases ni funciones.')

    def persistent_load(self, identificador):
        raise pickle.UnpicklingError('No se permiten referencias persistentes.')


class SerializadorPickle(SerializadorAgenda):
    def codificar(self, datos):
        return pickle.dumps(datos, protocol=4)

    def decodificar(self, contenido):
        stream = BytesIO(contenido)
        datos = LectorPickleDatos(stream).load()
        if stream.read(1):
            raise ValueError('El archivo contiene datos adicionales.')
        return datos


class ArchivoAgenda:
    """Agrega un serializador y reconstruye una Agenda tras validar su contrato.

    Guardar no sobrescribe archivos. Leer devuelve una Agenda nueva, equivalente
    en franjas y orden; no recupera cuentas, matrículas ni identidad de objetos.
    """
    def __init__(self, serializador):
        self._serializador = serializador

    def guardar(self, agenda, ruta):
        datos = {'version': 1, 'bloques': [[h.dia, h.inicio, h.fin] for h in agenda]}
        self._reconstruir(datos)
        contenido = self._serializador.codificar(datos)
        if len(contenido) > MAX_BYTES:
            raise ValueError('El archivo de agenda supera el límite permitido.')
        with Path(ruta).open('xb') as archivo:
            archivo.write(contenido)

    def leer(self, ruta):
        with Path(ruta).open('rb') as archivo:
            contenido = archivo.read(MAX_BYTES + 1)
        if len(contenido) > MAX_BYTES:
            raise ValueError('El archivo de agenda supera el límite permitido.')
        try:
            datos = self._serializador.decodificar(contenido)
            return self._reconstruir(datos)
        except (ValueError, TypeError, KeyError, EOFError, pickle.UnpicklingError, RecursionError) as error:
            raise ValueError('No se pudo leer la agenda: formato o contenido inválido.') from error

    @staticmethod
    def _reconstruir(datos):
        if type(datos) is not dict or set(datos) != {'version', 'bloques'} or type(datos['version']) is not int or datos['version'] != 1:
            raise ValueError('Versión de agenda no reconocida.')
        filas = datos['bloques']
        if type(filas) is not list or len(filas) > MAX_BLOQUES:
            raise ValueError('Lista de bloques inválida.')
        horarios = []
        for fila in filas:
            if type(fila) is not list or len(fila) != 3:
                raise ValueError('Bloque inválido.')
            dia, inicio, fin = fila
            if type(dia) is not int or not 1 <= dia <= 7:
                raise ValueError('Día inválido.')
            if any(type(h) is not str or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', h) for h in (inicio, fin)) or inicio >= fin:
                raise ValueError('Intervalo inválido.')
            horarios.append(Horario(dia, inicio, fin))
        return Agenda(horarios)


def agenda_publicada(base):
    """Solo franjas del período vigente, sin datos de estudiantes ni docentes."""
    conexion = sqlite3.connect(Path(base).resolve().as_uri() + '?mode=ro', uri=True)
    conexion.row_factory = sqlite3.Row
    try:
        conexion.execute('BEGIN')
        principales = conexion.execute('SELECT o.day,o.start,o.end FROM options o JOIN settings s ON o.period=s.period WHERE s.id=1 AND o.published=1 ORDER BY o.id').fetchall()
        adicionales = conexion.execute('SELECT b.day,b.start,b.end FROM option_blocks b JOIN options o ON b.option_id=o.id JOIN settings s ON o.period=s.period WHERE s.id=1 AND o.published=1 ORDER BY o.id,b.id').fetchall()
        return Agenda.desde_registros(principales) + Agenda.desde_registros(adicionales)
    finally:
        conexion.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description='Guardar o consultar franjas horarias locales sin modificar la matrícula.')
    parser.add_argument('accion', choices=('exportar', 'leer'))
    parser.add_argument('archivo', type=Path)
    parser.add_argument('--formato', choices=('json', 'pickle'), default='json')
    parser.add_argument('--base', type=Path, default=Path(__file__).resolve().parents[1]/'instance'/'matrilab.sqlite')
    args = parser.parse_args(argv)
    persistencia = ArchivoAgenda(SerializadorJSON() if args.formato == 'json' else SerializadorPickle())
    try:
        if args.accion == 'exportar':
            agenda = agenda_publicada(args.base)
            persistencia.guardar(agenda, args.archivo)
            if persistencia.leer(args.archivo) != agenda:
                raise ValueError('La agenda guardada no coincide con la exportada.')
            print(f'Archivo guardado: {len(agenda)} bloques.')
        else:
            agenda = persistencia.leer(args.archivo)
            print(f'{len(agenda)} bloques: {agenda}')
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
