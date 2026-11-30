from io import BytesIO
from zipfile import ZipFile
import pytest
from matrilab.imports.validation import validate_xlsx


@pytest.mark.parametrize('content',[
    '<worksheet><dimension ref="A1:XFD1048576"/></worksheet>',
    '<worksheet><mergeCells><mergeCell ref="A1:XFD1048576"/></mergeCells></worksheet>',
    '<worksheet><sheetData><row><c r="Z10001"/></row></sheetData></worksheet>',
])
def test_limites_se_validan_antes_de_expandir_el_libro(content):
    stream=BytesIO()
    with ZipFile(stream,'w') as archive:
        archive.writestr('[Content_Types].xml','<Types/>')
        archive.writestr('xl/worksheets/sheet1.xml',content)
    stream.seek(0)
    with pytest.raises(ValueError,match='límites'): validate_xlsx(stream)
