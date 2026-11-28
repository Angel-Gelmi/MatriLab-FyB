"""Extrae bloques de horarios como borradores, sin adivinar datos ambiguos."""
import re
from openpyxl import load_workbook

DIAS = {'lunes': 1, 'martes': 2, 'miercoles': 3, 'miércoles': 3, 'jueves': 4, 'viernes': 5, 'sabado': 6, 'sábado': 6}

def leer_excel(archivo):
    wb = load_workbook(archivo, data_only=True)
    resultado = []
    for hoja in wb:
        titulo = ' '.join(str(hoja.cell(r, 1).value or '') for r in (1, 2))
        lab = re.search(r'Laboratorio\s*\d+', titulo, re.I)
        aula = re.search(r'Aula\s*([\w-]+)', titulo, re.I)
        semestre = re.search(r'(20\d\d\s*-\s*(?:I{1,3}|[12]))', titulo, re.I)
        dias = {}; virtual = False
        for row in range(1, hoja.max_row + 1):
            val = str(hoja.cell(row, 1).value or '').strip()
            if 'virtual' in val.lower(): virtual = True
            nuevas = {c: DIAS[str(hoja.cell(row, c).value).strip().lower()] for c in range(2, hoja.max_column + 1) if str(hoja.cell(row, c).value or '').strip().lower() in DIAS}
            if nuevas: dias = nuevas; continue
            horas = re.findall(r'(\d{1,2}):?(\d{2})', val)
            if len(horas) < 2: continue
            inicio = ':'.join(horas[0]); fin_fila = ':'.join(horas[1])
            for col, dia in dias.items():
                celda = hoja.cell(row, col); codigo = str(celda.value or '').strip()
                if not codigo: continue
                detalle = str(hoja.cell(row, col + 1).value or '').strip()
                if not detalle: continue
                fin = fin_fila
                for merged in hoja.merged_cells.ranges:
                    if merged.min_row == row and merged.min_col == col and merged.max_row > row:
                        limite = str(hoja.cell(merged.max_row, 1).value or '')
                        partes = re.findall(r'(\d{1,2}):?(\d{2})', limite)
                        if len(partes) >= 2: fin = ':'.join(partes[1])
                        break
                lineas = [x.strip() for x in detalle.splitlines() if x.strip()]
                grupo = ''
                if lineas and re.fullmatch(r'G\s*\d+', lineas[-1], re.I): grupo = lineas.pop().replace(' ', '').upper()
                docente = ''
                if len(lineas) > 1:
                    ultimo = lineas[-1]
                    if not re.match(r'(PLAZA|VIRTUAL)', ultimo, re.I): docente = lineas.pop()
                nombre = ' '.join(lineas).strip()
                nombre = re.sub(r'^' + re.escape(codigo) + r'\s*', '', nombre, flags=re.I)
                resultado.append(dict(curso=nombre, grupo=grupo, docente=docente, origen=f'{hoja.title}!{celda.coordinate}', periodo=semestre.group(1).replace(' ', '') if semestre else '', laboratorio=lab.group(0) if lab else hoja.title, aula=aula.group(1) if aula else '', codigo=codigo.upper(), detalle=detalle, dia=dia, inicio=inicio, fin=fin, modalidad='Virtual' if virtual or 'VIRTUAL' in detalle.upper() else 'Presencial'))
    return resultado
