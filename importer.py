"""Extrae bloques de horarios como borradores, sin adivinar datos ambiguos."""
import re
from zipfile import BadZipFile, ZipFile
from openpyxl import load_workbook
from matrilab.imports.validation import validate_xlsx

DIAS = {'lunes': 1, 'martes': 2, 'miercoles': 3, 'miércoles': 3, 'jueves': 4, 'viernes': 5, 'sabado': 6, 'sábado': 6, 'domingo': 7}

def leer_excel(archivo):
    validate_xlsx(archivo)
    try:
        with ZipFile(archivo) as archive:
            entries=archive.infolist()
            if len(entries)>2000 or sum(entry.file_size for entry in entries)>100*1024*1024:
                raise ValueError('El libro supera el límite de contenido permitido.')
            if '[Content_Types].xml' not in archive.namelist():
                raise ValueError('El archivo no es un libro XLSX válido.')
        if hasattr(archivo,'seek'): archivo.seek(0)
        wb = load_workbook(archivo, data_only=False, keep_links=False)
    except (BadZipFile, OSError, KeyError) as error:
        raise ValueError('El archivo no es un libro XLSX válido.') from error
    try:
        return extraer_borradores(wb)
    finally:
        wb.close()


def extraer_borradores(wb):
    resultado = []
    for hoja in wb:
        count_before=len(resultado)
        if hoja.max_row>10000 or hoja.max_column>200 or len(wb.worksheets)>100:
            raise ValueError('El libro supera los límites de hojas, filas o columnas.')
        if any(cell.data_type=='f' for row in hoja.iter_rows() for cell in row):
            raise ValueError(f'La hoja {hoja.title} contiene fórmulas; reemplázalas por valores antes de importar.')
        titulo = ' '.join(str(hoja.cell(r, 1).value or '') for r in (1, 2))
        lab = re.search(r'Laboratorio\s*\d+', titulo, re.I)
        aula = re.search(r'Aula\s*([\w-]+)', titulo, re.I)
        semestre = re.search(r'(20\d\d\s*-\s*(?:I{1,3}|[12]))', titulo, re.I)
        dias = {}; virtual = False
        for row in range(1, hoja.max_row + 1):
            val = str(hoja.cell(row, 1).value or '').strip()
            if 'virtual' in val.lower(): virtual = True
            if 'presencial' in val.lower(): virtual = False
            nuevas = {c: DIAS[str(hoja.cell(row, c).value).strip().lower()] for c in range(2, hoja.max_column + 1) if str(hoja.cell(row, c).value or '').strip().lower() in DIAS}
            if nuevas: dias = nuevas; continue
            horas = re.findall(r'(\d{1,2}):?(\d{2})', val)
            inicio = ':'.join(piece.zfill(2) for piece in horas[0]) if len(horas)>=2 else ''
            fin_fila = ':'.join(piece.zfill(2) for piece in horas[1]) if len(horas)>=2 else ''
            for col, dia in dias.items():
                celda = hoja.cell(row, col); codigo = str(celda.value or '').strip()
                detalle = str(hoja.cell(row, col + 1).value or '').strip()
                if not codigo and not detalle: continue
                if codigo.casefold() in ('código','codigo') and detalle.casefold() in ('curso y docente','curso / docente','curso /docente'):
                    continue
                if codigo.casefold() in DIAS and not detalle:
                    continue
                fin = fin_fila
                origen = f'{hoja.title}!{celda.coordinate}'
                for merged in hoja.merged_cells.ranges:
                    if merged.min_row == row and merged.min_col in (col,col+1) and merged.max_col <= col+1:
                        origen = f'{hoja.title}!{merged}'
                        if merged.max_row > row:
                            limite = str(hoja.cell(merged.max_row, 1).value or '')
                            partes = re.findall(r'(\d{1,2}):?(\d{2})', limite)
                            if len(partes) >= 2: fin = ':'.join(piece.zfill(2) for piece in partes[1])
                lineas = [x.strip() for x in detalle.splitlines() if x.strip()]
                grupo = ''
                if lineas and re.fullmatch(r'G\s*\d+', lineas[-1], re.I): grupo = lineas.pop().replace(' ', '').upper()
                plaza_pendiente = bool(lineas and re.fullmatch(r'PLAZA\s*\d*', lineas[-1], re.I))
                if plaza_pendiente: lineas.pop()
                docente = ''
                if len(lineas) > 1 and not plaza_pendiente:
                    ultimo = lineas[-1]
                    if not re.match(r'(PLAZA|VIRTUAL)', ultimo, re.I): docente = lineas.pop()
                nombre = ' '.join(lineas).strip()
                nombre = re.sub(r'^' + re.escape(codigo) + r'\s*', '', nombre, flags=re.I)
                raw=detalle if len(horas)>=2 else f'Horario sin interpretar: {val}\nCódigo: {codigo}\n{detalle}'
                resultado.append(dict(curso=nombre, grupo=grupo, docente=docente, origen=origen, periodo=semestre.group(1).replace(' ', '') if semestre else '', laboratorio=lab.group(0) if lab else '', aula=aula.group(1) if aula else '', codigo=codigo.upper(), detalle=raw, dia=dia, inicio=inicio, fin=fin, modalidad='Virtual' if virtual or 'VIRTUAL' in detalle.upper() else 'Presencial'))
        source_text='\n'.join(f'{cell.coordinate}: {cell.value}' for cells in hoja.iter_rows() for cell in cells if cell.value is not None)
        if len(resultado)==count_before and source_text:
            resultado.append(dict(curso='',grupo='',docente='',origen=f'{hoja.title}!{hoja.calculate_dimension()}',periodo='',laboratorio='',aula='',codigo='',detalle='Hoja sin estructura reconocida. Revisar manualmente:\n'+source_text,dia=0,inicio='',fin='',modalidad='Presencial'))
        elif len(resultado)>count_before:
            resultado[count_before]['detalle']+='\n\nContenido de la hoja para comprobar la extracción:\n'+source_text
    return resultado
