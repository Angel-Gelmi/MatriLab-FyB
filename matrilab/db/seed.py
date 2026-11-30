"""Datos ficticios optativos, exclusivamente para una base vacía."""
from datetime import timedelta
from werkzeug.security import generate_password_hash
from matrilab.db.connection import immediate_transaction


def seed_demo(conn,password,instant):
    if len(password)<8: raise ValueError('La contraseña de demostración debe tener al menos ocho caracteres.')
    with immediate_transaction(conn):
        if any(conn.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone() for table in ('users','options','selections','carts')):
            raise ValueError('La demostración requiere una base vacía; no modifica cuentas o datos existentes.')
        hashed=generate_password_hash(password)
        conn.execute("INSERT INTO users(code,name,password,role) VALUES('DEMOADMIN','Administración ficticia',?,'admin')",(hashed,))
        student=conn.execute("INSERT INTO users(code,name,password,role) VALUES('DEMO001','Ana Rojas (ficticia)',?,'student')",(hashed,)).lastrowid
        conn.execute("INSERT INTO student_profiles VALUES(?,'Rojas','Ana (ficticia)','000000000')",(student,))
        conn.execute("UPDATE settings SET period='DEMO',enroll_start=?,enroll_end=?,change_start=NULL,change_end=NULL",((instant-timedelta(hours=1)).isoformat(),(instant+timedelta(days=1)).isoformat()))
        for day,series in enumerate((100,200,300,400,500),1):
            conn.execute("INSERT INTO options(period,code,course,series,group_name,teacher,lab,room,day,start,end,mode,capacity,published) VALUES('DEMO',?,?,?,'G1','Por asignar','Laboratorio ficticio','Aula ficticia',?,'08:00','10:00','Presencial',2,0)",
                         (f'DEMO-{series}',f'Curso ficticio {series}',series,day))
