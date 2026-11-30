from io import BytesIO

from openpyxl import Workbook
import pytest

from importer import leer_excel


def workbook():
    book = Workbook()
    sheet = book.active
    sheet.title = 'Laboratorio'
    sheet['A1'] = 'Laboratorio 1 Aula A 2026-I'
    sheet['B3'] = 'Lunes'
    sheet['D3'] = 'Miércoles'
    sheet['A4'] = '07:00 - 08:00'
    sheet['A5'] = '08:00 - 09:00'
    sheet['B4'] = 'FB-100'
    sheet.merge_cells('B4:B5')
    sheet['C4'] = 'Química\nG1'
    sheet['E4'] = 'Curso sin código\nG2'
    output = BytesIO()
    book.save(output)
    output.seek(0)
    return output


def test_hojas_celdas_combinadas_y_datos_incompletos_revisables():
    rows = leer_excel(workbook())
    assert len(rows) == 2
    assert rows[0]['origen'] == 'Laboratorio!B4:B5'
    assert (rows[0]['inicio'], rows[0]['fin']) == ('07:00', '09:00')
    assert rows[1]['codigo'] == '' and 'Curso sin código' in rows[1]['detalle']


def test_rechaza_formulas_y_archivos_no_excel():
    book = Workbook()
    book.active['A1'] = '=1+1'
    output = BytesIO()
    book.save(output)
    output.seek(0)
    with pytest.raises(ValueError, match='fórmulas'):
        leer_excel(output)
    with pytest.raises(ValueError, match='XLSX'):
        leer_excel(BytesIO(b'no es un excel'))


def test_hoja_no_reconocida_no_se_omite_silenciosamente():
    book=Workbook(); book.active['D5']='Horario pendiente en un formato diferente'
    output=BytesIO(); book.save(output); output.seek(0)
    rows=leer_excel(output)
    assert len(rows)==1
    assert rows[0]['dia']==0 and rows[0]['inicio']==''
    assert 'D5: Horario pendiente' in rows[0]['detalle']


def test_encabezados_no_son_clases_y_plaza_no_es_docente():
    book=Workbook(); sheet=book.active
    sheet['A1']='Laboratorio 01 Aula H-212 2026-I'
    sheet['B3']='Lunes'; sheet['B4']='Codigo'; sheet['C4']='Curso y docente'
    sheet['A5']='08:00 - 09:00'; sheet['A6']='09:00 - 10:00'; sheet['A7']='10:00 - 11:00'
    sheet['B5']='FB-100'; sheet['C5']='Taller de Farmacia\nCELIA MARTINEZ'
    sheet.merge_cells('B5:B7'); sheet.merge_cells('C5:C7')
    sheet['D3']='Martes'; sheet['D4']='Codigo'; sheet['E4']='Curso y docente'
    sheet['D5']='FB-200'; sheet['E5']='Innovacion\nTecnologica\nPLAZA 03'
    output=BytesIO(); book.save(output); output.seek(0)
    rows=leer_excel(output)
    assert len(rows)==2
    a=next(r for r in rows if r['codigo']=='FB-100')
    assert (a['inicio'],a['fin'],a['aula'],a['docente'])==('08:00','11:00','H-212','CELIA MARTINEZ')
    b=next(r for r in rows if r['codigo']=='FB-200')
    assert b['curso']=='Innovacion Tecnologica' and b['docente']==''
