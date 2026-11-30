from io import BytesIO
from openpyxl import Workbook
from werkzeug.security import check_password_hash
import app as mod
from matrilab.imports.students import leer_registros


def listing():
    book=Workbook();sheet=book.active;sheet.title='A-IS-282'
    sheet.merge_cells('B2:F2');sheet['B2']='Listado de estudiantes'
    for col,value in enumerate(['#','Código','Nombre Completo','Correo','Teléfono'],2):sheet.cell(10,col,value)
    for col,value in enumerate([1,'00001234','DE LA CRUZ RAMOS, ANA MARIA','ana@example.edu','009876543'],2):sheet.cell(11,col,value)
    sheet['G11']=1
    for col,value in enumerate([2,'00005678','ROJAS PEREZ LUIS JOSE','luis@example.edu',987654321],2):sheet.cell(12,col,value)
    book.create_sheet('Notas')['A1']='Documento informativo'
    output=BytesIO();book.save(output);book.close();output.seek(0);return output


def test_reconoce_fila_10_columnas_desplazadas_y_hoja_adicional():
    rows,errors=leer_registros(listing())
    assert not errors and len(rows)==2
    assert rows[0]['surnames']=='DE LA CRUZ RAMOS' and rows[0]['names']=='ANA MARIA'
    assert rows[0]['code']=='00001234' and rows[0]['phone']=='009876543'
    assert rows[1]['suggested'] and rows[1]['origin']=='A-IS-282, fila 12'


def test_listado_revisa_corrige_crea_cuentas_y_conserva_datos(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'students.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db();mod.db().execute("INSERT INTO users VALUES(1,'ADMIN','Admin','hash','admin')")
    client=mod.app.test_client()
    with client.session_transaction() as s:s.update(user_id=1,csrf='test')
    response=client.post('/admin/estudiantes/importar',data={'csrf':'test','file':(listing(),'Listado de alumnos.xlsx')})
    assert response.status_code==302
    preview=client.get(response.location).get_data(as_text=True)
    assert 'ana@example.edu' in preview and 'Separación sugerida' in preview
    with mod.app.app_context():assert mod.db().execute('SELECT count(*) FROM users').fetchone()[0]==1
    client.post(response.location,data={'csrf':'test','confirm':'si','surnames_1':'ROJAS PEREZ','names_1':'LUIS JOSE'})
    with mod.app.app_context():
        c=mod.db();user=c.execute("SELECT * FROM users WHERE code='00001234'").fetchone()
        assert check_password_hash(user['password'],'00001234')
        assert c.execute('SELECT phone FROM student_profiles WHERE user_id=?',(user['id'],)).fetchone()[0]=='009876543'
        row=c.execute('SELECT * FROM student_contacts WHERE user_id=?',(user['id'],)).fetchone()
        assert row['email']=='ana@example.edu' and row['full_name']=='DE LA CRUZ RAMOS, ANA MARIA'


def test_error_descriptivo_en_vez_de_mensaje_generico(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'invalid.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db();mod.db().execute("INSERT INTO users VALUES(1,'ADMIN','Admin','hash','admin')")
    client=mod.app.test_client()
    with client.session_transaction() as s:s.update(user_id=1,csrf='test')
    book=Workbook();book.active['A1']='Sin columnas';out=BytesIO();book.save(out);out.seek(0)
    response=client.post('/admin/estudiantes/importar',data={'csrf':'test','file':(out,'incorrecto.xlsx')},follow_redirects=True)
    assert 'No se encontraron encabezados' in response.get_data(as_text=True)
