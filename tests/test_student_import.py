from io import BytesIO

from openpyxl import Workbook, load_workbook
import pytest
from werkzeug.security import check_password_hash, generate_password_hash

import app as mod
from matrilab.imports.students import plantilla, importar_estudiantes


def test_plantilla_contiene_campos_de_estudiante():
    book=load_workbook(plantilla(), read_only=True)
    assert list(next(book.active.values)) == ['apellidos','nombres','codigo_universitario','celular']
    book.close()


def test_importacion_parcial_conserva_codigos_y_contrasenas(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'estudiantes.sqlite'),SECRET_KEY='test')
    book=Workbook(); sheet=book.active
    sheet.append(['apellidos','nombres','codigo_universitario','celular'])
    sheet.append(['Rojas','Ana','00001234','900000001'])
    sheet.append(['Ya','Existe','E01','900000002'])
    sheet.append(['Sin código','Estudiante','','900000003'])
    stream=BytesIO(); book.save(stream); book.close(); stream.seek(0)
    old_hash=generate_password_hash('contrasena-anterior')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        db.execute("INSERT INTO users(code,name,password,role) VALUES('E01','Existente',?,'student')",(old_hash,))
        accepted, errors=importar_estudiantes(stream,db)
        assert accepted==1 and len(errors)==2
        created=db.execute("SELECT * FROM users WHERE code='00001234'").fetchone()
        assert check_password_hash(created['password'],'00001234')
        assert db.execute("SELECT password FROM users WHERE code='E01'").fetchone()[0]==old_hash
        assert db.execute("SELECT surnames,names,phone FROM student_profiles WHERE user_id=?",(created['id'],)).fetchone()['phone']=='900000001'


def test_rechaza_formulas_y_conserva_ceros_del_formato_numerico(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'estudiantes.sqlite'),SECRET_KEY='test')
    book=Workbook(); sheet=book.active
    sheet.append(['apellidos','nombres','codigo_universitario','celular'])
    sheet.append(['Apellido','Nombre',123,'900000000'])
    sheet['C2'].number_format='00000000'
    sheet.append(['Apellido','Otro','=1+1','900000001'])
    stream=BytesIO(); book.save(stream); book.close(); stream.seek(0)
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        accepted,errors=importar_estudiantes(stream,db)
        assert accepted==1 and len(errors)==1 and 'fórmulas' in errors[0]
        assert db.execute("SELECT count(*) FROM users WHERE code='00000123'").fetchone()[0]==1


def test_libro_invalido_no_modifica_la_base(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'estudiantes.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        with pytest.raises(ValueError):
            importar_estudiantes(BytesIO(b'no es un excel'),db)
        assert db.execute('SELECT count(*) FROM users').fetchone()[0]==0
