from io import BytesIO

from openpyxl import load_workbook
import pytest

import app as mod
from matrilab.services.reports import reporte_matriculas


def test_reporte_resumen_lista_confirmados_con_celular(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'prueba.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        db.execute("INSERT INTO users(code,name,password,role) VALUES('001','Prueba','h','student')")
        db.execute("INSERT INTO student_profiles(user_id,surnames,names,phone) VALUES(1,'=Apellido','Ana','900000001')")
        db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G1','D','L','A',1,'08:00','10:00','Presencial',2,1)")
        db.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,1,'confirmed','2026-01-01')")
        db.execute("INSERT INTO users(code,name,password,role) VALUES('002','Pendiente','h','student')")
        db.execute("INSERT INTO student_profiles(user_id,surnames,names,phone) VALUES(2,'No','Confirmado','900000002')")
        db.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(2,1,'reserved','2026-01-01')")
        stream=reporte_matriculas(db,'2026-I')
    book=load_workbook(stream,data_only=False); sheet=book['Lista completa']
    assert book.sheetnames==['Resumen','Lista completa']
    assert book['Resumen']['B2'].value==1
    rows=list(sheet.values)
    assert any('=Apellido' in row for row in rows)
    assert any('900000001' in row for row in rows)
    assert all('Confirmado' not in str(row) for row in rows)
    assert any(cell.value=='=Apellido' and cell.data_type=='s' for row in sheet for cell in row)
    book.close()


def test_reporte_exige_datos_completos_en_cuentas_antiguas(tmp_path):
    mod.app.config.update(TESTING=True,DATABASE=str(tmp_path/'prueba.sqlite'),SECRET_KEY='test')
    with mod.app.app_context():
        mod.init_db(); db=mod.db()
        db.execute("INSERT INTO users(code,name,password,role) VALUES('001','Prueba','h','student')")
        db.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('2026-I','C','Curso',200,'G1','D','L','A',1,'08:00','10:00','Presencial',2,1)")
        db.execute("INSERT INTO selections(user_id,option_id,status,created) VALUES(1,1,'confirmed','2026-01-01')")
        with pytest.raises(ValueError,match='perfil'):
            reporte_matriculas(db,'2026-I')
