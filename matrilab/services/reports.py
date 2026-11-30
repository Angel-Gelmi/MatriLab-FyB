"""Exportación administrativa: una matrícula por fila, con todos sus bloques."""
from collections import Counter
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

DAYS=('', 'Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo')


def reporte_matriculas(conn, periodo):
    rows=conn.execute('''SELECT s.id AS selection_id,o.*,u.code AS student_code,
        p.surnames,p.names,p.phone FROM selections s JOIN options o ON o.id=s.option_id
        JOIN users u ON u.id=s.user_id LEFT JOIN student_profiles p ON p.user_id=u.id
        WHERE s.status='confirmed' AND o.period=?
        ORDER BY o.course COLLATE NOCASE,o.day,o.start,o.code,p.surnames COLLATE NOCASE,
        p.names COLLATE NOCASE,u.code''',(periodo,)).fetchall()
    if any(r['surnames'] is None or r['names'] is None or r['phone'] is None for r in rows):
        raise ValueError('Hay estudiantes matriculados sin perfil completo; completa apellidos, nombres y celular antes de exportar.')
    book=Workbook(); summary=book.active; summary.title='Resumen'
    summary.append(['Semestre',periodo])
    summary.append(['Matrículas confirmadas',len(rows)])
    summary.append(['Estudiantes',len({r['student_code'] for r in rows})])
    summary.append(['Código del curso','Curso','Matrículas confirmadas'])
    for (code,course),count in sorted(Counter((r['code'],r['course']) for r in rows).items(),key=lambda item:(item[0][1].casefold(),item[0][0])):
        summary.append([code,course,count])
    sheet=book.create_sheet('Lista completa')
    sheet.append(['Semestre','Código del curso','Curso','Día','Inicio','Fin','Laboratorio','Aula','Modalidad','Apellidos','Nombres','Código universitario','Celular','Otros bloques'])
    for r in rows:
        extras=conn.execute('SELECT * FROM option_blocks WHERE option_id=? ORDER BY day,start',(r['id'],)).fetchall()
        detail='; '.join(f"{DAYS[b['day']]} {b['start']}–{b['end']} · {b['lab']} {b['room']} · {b['mode']}" for b in extras)
        sheet.append([periodo,r['code'],r['course'],DAYS[r['day']],r['start'],r['end'],r['lab'],r['room'],r['mode'],r['surnames'],r['names'],r['student_code'],r['phone'],detail])
    for ws in book:
        for row in ws:
            for cell in row:
                if isinstance(cell.value,str): cell.data_type='s'
        header=4 if ws==summary else 1
        for cell in ws[header]:
            cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='075548')
        ws.freeze_panes=f'A{header+1}'
        ws.auto_filter.ref=f'A{header}:{ws.cell(ws.max_row,ws.max_column).coordinate}'
        for column in ws.columns:
            ws.column_dimensions[column[0].column_letter].width=min(45,max(16,max(len(str(c.value or '')) for c in column)+2))
    result=BytesIO();book.save(result);book.close();result.seek(0)
    return result
