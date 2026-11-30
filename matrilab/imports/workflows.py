"""Importadores polimórficos usados en la revisión administrativa real."""
from abc import ABC, abstractmethod

from importer import leer_excel
from matrilab.imports.students import revisar_estudiantes, aplicar_estudiantes


class ImportadorExcel(ABC):
    @property
    @abstractmethod
    def destino(self):
        """Vista administrativa que recibe el resultado."""

    @abstractmethod
    def preparar(self, stream, conexion, periodo):
        """Lee y propone cambios sin aplicarlos a cuentas u horarios."""

    @abstractmethod
    def aplicar(self, conexion, propuesta, periodo):
        """Aplica una propuesta validada dentro de la transacción del llamador."""


class ImportadorEstudiantes(ImportadorExcel):
    @property
    def destino(self):
        return 'usuarios'

    def preparar(self, stream, conexion, periodo):
        return revisar_estudiantes(stream, conexion)

    def aplicar(self, conexion, propuesta, periodo):
        if not propuesta['changes']:
            raise ValueError('El archivo no contiene filas válidas para aplicar.')
        aplicar_estudiantes(conexion, propuesta['changes'])


class ImportadorHorarios(ImportadorExcel):
    @property
    def destino(self):
        return 'oferta'

    def preparar(self, stream, conexion, periodo):
        rows = leer_excel(stream)
        if not rows:
            raise ValueError('No se encontraron bloques compatibles.')
        if self._publicada(conexion, periodo):
            raise ValueError('La oferta publicada no admite horarios nuevos.')
        return dict(rows=rows, replaced=conexion.execute('SELECT count(*) FROM options WHERE period=?', (periodo,)).fetchone()[0])

    def _publicada(self, conexion, periodo):
        return bool(conexion.execute('SELECT 1 FROM published_offers WHERE period=?', (periodo,)).fetchone() or conexion.execute('SELECT 1 FROM options WHERE period=? AND published=1 LIMIT 1', (periodo,)).fetchone())

    def aplicar(self, conexion, propuesta, periodo):
        if self._publicada(conexion, periodo):
            raise ValueError('La oferta publicada permanece bloqueada.')
        if conexion.execute('SELECT 1 FROM selections s JOIN options o ON o.id=s.option_id WHERE o.period=? LIMIT 1', (periodo,)).fetchone():
            raise ValueError('No se pueden reemplazar horarios con matrículas o historial.')
        conexion.execute('DELETE FROM option_blocks WHERE option_id IN (SELECT id FROM options WHERE period=?)', (periodo,))
        conexion.execute('DELETE FROM options WHERE period=? AND published=0', (periodo,))
        for row in propuesta['rows']:
            raw = f"Semestre indicado en el archivo: {row['periodo'] or 'sin indicar'}\nHorario original: día {row['dia']} {row['inicio']}–{row['fin']}\n{row['detalle']}"
            conexion.execute('INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published,origin,raw) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)', (periodo,row['codigo'],row['curso'],0,row['grupo'],row['docente'],row['laboratorio'],row['aula'],row['dia'],row['inicio'],row['fin'],row['modalidad'],15,row['origen'],raw))


def importador_para(tipo):
    """La ruta usa el mismo contrato, cualquiera que sea el contenido del Excel."""
    tipos = {'schedule': ImportadorHorarios, 'students': ImportadorEstudiantes}
    if tipo not in tipos:
        raise ValueError('Tipo de importación desconocido.')
    return tipos[tipo]()
