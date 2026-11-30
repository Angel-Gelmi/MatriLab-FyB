"""Límites previos a openpyxl, incluidos rangos combinados y dimensiones."""
from zipfile import ZipFile, BadZipFile
from xml.etree.ElementTree import iterparse, ParseError
from openpyxl.utils.cell import range_boundaries

MAX_BYTES=100*1024*1024
MAX_CELLS=200000


def validate_xlsx(source):
    if hasattr(source,'seek'): source.seek(0)
    try:
        with ZipFile(source) as archive:
            entries=archive.infolist()
            if len(entries)>2000 or sum(entry.file_size for entry in entries)>MAX_BYTES:
                raise ValueError('El libro supera el límite de contenido permitido.')
            if '[Content_Types].xml' not in archive.namelist():
                raise ValueError('El archivo no es un libro XLSX válido.')
            sheets=[entry for entry in entries if entry.filename.startswith('xl/worksheets/') and entry.filename.endswith('.xml')]
            if len(sheets)>100: raise ValueError('El libro tiene demasiadas hojas.')
            cells=0; expanded=0
            for sheet in sheets:
                with archive.open(sheet) as file:
                    for event,element in iterparse(file,events=('end',)):
                        kind=element.tag.rsplit('}',1)[-1]
                        if kind in ('dimension','mergeCell','c'):
                            ref=element.attrib.get('r' if kind=='c' else 'ref','')
                            if ref:
                                left,top,right,bottom=range_boundaries(ref)
                                if any(value is None for value in (left,top,right,bottom)) or right>200 or bottom>10000:
                                    raise ValueError('La hoja supera los límites de filas o columnas.')
                                if kind=='mergeCell': expanded+=(right-left+1)*(bottom-top+1)
                        if kind=='c': cells+=1
                        if cells+expanded>MAX_CELLS:
                            raise ValueError('El libro contiene demasiadas celdas o rangos combinados.')
                        element.clear()
    except (BadZipFile,OSError,KeyError,ParseError) as error:
        raise ValueError('El archivo no es un libro XLSX válido.') from error
    finally:
        if hasattr(source,'seek'): source.seek(0)
