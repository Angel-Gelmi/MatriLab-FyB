"""Plantilla e importación supervisada de cuentas de estudiantes."""

from io import BytesIO
from zipfile import BadZipFile, ZipFile
import re
import unicodedata

from openpyxl import Workbook, load_workbook
from werkzeug.security import generate_password_hash

from matrilab.db.connection import immediate_transaction
from matrilab.imports.validation import validate_xlsx

HEADERS = ('apellidos', 'nombres', 'codigo_universitario', 'celular')
MAX_UNCOMPRESSED = 100 * 1024 * 1024
MAX_ROWS = 10000


def plantilla():
    book=Workbook(); sheet=book.active; sheet.title='Estudiantes'
    sheet.append(list(HEADERS))
    sheet.column_dimensions['C'].number_format='@'
    sheet.column_dimensions['D'].number_format='@'
    stream=BytesIO(); book.save(stream); book.close(); stream.seek(0)
    return stream


def _text(cell):
    value=cell.value
    if cell.data_type == 'f':
        raise ValueError('No se permiten fórmulas en los datos.')
    if value is None:
        return ''
    if isinstance(value, bool):
        raise ValueError('El valor no es texto ni un número válido.')
    if isinstance(value, (int,float)):
        if int(value) != value:
            raise ValueError('El valor numérico debe ser entero.')
        value=str(int(value))
        if re.fullmatch(r'0+',cell.number_format or ''):
            value=value.zfill(len(cell.number_format))
    return str(value).strip()


def _header(value):
    text=unicodedata.normalize('NFKD',str(value or '').strip().casefold())
    return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in text if not unicodedata.combining(c))).strip()


def leer_registros(stream):
    """Lee y valida sin modificar ninguna cuenta."""
    validate_xlsx(stream)
    stream.seek(0)
    try:
        with ZipFile(stream) as archive:
            files=archive.infolist()
            if len(files)>2000 or sum(item.file_size for item in files)>MAX_UNCOMPRESSED:
                raise ValueError('El libro supera el límite de contenido permitido.')
            if '[Content_Types].xml' not in archive.namelist():
                raise ValueError('El archivo no es un libro XLSX válido.')
        stream.seek(0)
        book=load_workbook(stream,read_only=True,data_only=False,keep_links=False)
    except (BadZipFile,OSError,KeyError) as error:
        raise ValueError('El archivo no es un libro XLSX válido.') from error
    try:
        parsed=[]; errors=[]; seen=set(); matched=0
        aliases={'codigo':'code','codigo universitario':'code','codigo de estudiante':'code',
                 'nombre completo':'full_name','apellidos y nombres':'full_name',
                 'apellidos':'surnames','nombres':'names','celular':'phone','telefono':'phone',
                 'correo':'email','correo electronico':'email','email':'email'}
        for sheet in book.worksheets:
            if sheet.max_row>MAX_ROWS+100 or sheet.max_column>100:
                raise ValueError(f'La hoja {sheet.title} supera los límites permitidos.')
            mapping=None
            for number,row in enumerate(sheet.iter_rows(),1):
                if mapping is None:
                    if number>100: break
                    candidate={aliases[_header(c.value)]:i for i,c in enumerate(row) if _header(c.value) in aliases}
                    if {'code','phone'}<=candidate.keys() and ('full_name' in candidate or {'surnames','names'}<=candidate.keys()):
                        keys=[aliases[_header(c.value)] for c in row if _header(c.value) in aliases]
                        if len(keys)!=len(set(keys)):raise ValueError(f'La hoja {sheet.title} tiene columnas repetidas; revisa sus encabezados.')
                        mapping=candidate;matched+=1
                    continue
                if all(row[i].value is None for i in mapping.values()):continue
                if _header(row[mapping['code']].value) in ('codigo','codigo universitario'):continue
                origin=f'{sheet.title}, fila {number}'
                try:
                    data={key:_text(row[i]) for key,i in mapping.items()}
                    full=data.get('full_name','');suggested=False
                    if 'surnames' not in data or 'names' not in data:
                        if ',' in full:
                            surnames,names=(part.strip() for part in full.split(',',1))
                        else:
                            parts=full.split();surnames=' '.join(parts[:2]);names=' '.join(parts[2:]);suggested=True
                        data.update(surnames=surnames,names=names)
                    if not all(data.get(k) for k in ('code','phone','surnames','names')):
                        raise ValueError('Falta código, teléfono o nombre completo; completa los datos en el Excel.')
                    if any(len(data.get(k,''))>limit for k,limit in [('code',50),('phone',30),('surnames',150),('names',150),('full_name',300),('email',254)]):
                        raise ValueError('Un dato supera la longitud permitida.')
                    if data.get('email') and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',data['email']):
                        raise ValueError('El correo no tiene un formato válido.')
                    if data['code'] in seen:raise ValueError('Código repetido en el archivo; conserva una sola fila por estudiante.')
                    seen.add(data['code']);data.update(number=number,origin=origin,suggested=suggested)
                    parsed.append(data)
                    if len(parsed)>MAX_ROWS:raise ValueError('El libro supera el límite total de estudiantes.')
                except (ValueError,OverflowError) as error:
                    errors.append(f'{origin}: {error}')
        if not matched:
            raise ValueError('No se encontraron encabezados de estudiantes. Usa Código, Nombre Completo y Teléfono; Correo es opcional. También se admite la plantilla de apellidos y nombres separados.')
    finally:
        book.close()
    return parsed, errors


def leer_estudiantes(stream):
    rows,errors=leer_registros(stream)
    return [(r['number'],r['surnames'],r['names'],r['code'],r['phone']) for r in rows],errors


def revisar_estudiantes(stream, conn):
    parsed, errors=leer_registros(stream)
    changes=[]
    for r in parsed:
        number=r['number'];code=r['code']
        old=conn.execute('''SELECT u.id,u.role,p.surnames,p.names,p.phone,c.email FROM users u
            LEFT JOIN student_profiles p ON p.user_id=u.id LEFT JOIN student_contacts c ON c.user_id=u.id WHERE u.code=?''',(code,)).fetchone()
        if old and old['role']!='student':
            errors.append(f'Fila {number}: código reservado para Administración.'); continue
        new={key:r[key] for key in ('surnames','names','phone')}
        new['email']=r.get('email',old['email'] if old else '') or ''
        previous={key:old[key] for key in new} if old else None
        changes.append(dict(number=number,code=code,new=new,previous=previous,origin=r['origin'],full_name=r.get('full_name',''),suggested=r['suggested'],
                            action='Sin cambios' if previous==new else ('Actualizar' if old else 'Crear')))
    return dict(changes=changes, errors=errors)


def aplicar_estudiantes(conn, changes):
    """El llamador mantiene una transacción y valida la revisión original."""
    for change in changes:
        data=change['new']; code=change['code']
        old=conn.execute('SELECT id,role FROM users WHERE code=?',(code,)).fetchone()
        if old and old['role']!='student': raise ValueError('No se puede modificar una cuenta administrativa.')
        name=f"{data['surnames']}, {data['names']}"
        if old:
            uid=old['id']; conn.execute('UPDATE users SET name=? WHERE id=?',(name,uid))
        else:
            uid=conn.execute("INSERT INTO users(code,name,password,role) VALUES(?,?,?,'student')",
                             (code,name,generate_password_hash(code))).lastrowid
        conn.execute('''INSERT INTO student_profiles VALUES(?,?,?,?) ON CONFLICT(user_id)
            DO UPDATE SET surnames=excluded.surnames,names=excluded.names,phone=excluded.phone''',
            (uid,data['surnames'],data['names'],data['phone']))
        conn.execute('''INSERT INTO student_contacts(user_id,email,full_name) VALUES(?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET email=excluded.email,
            full_name=CASE WHEN excluded.full_name='' THEN student_contacts.full_name ELSE excluded.full_name END''',
            (uid,data.get('email',''),change.get('full_name','')))


def importar_estudiantes(stream, conn):
    """Compatibilidad del importador interno de altas; la web usa revisión previa."""
    parsed,errors=leer_estudiantes(stream)
    accepted=0
    with immediate_transaction(conn):
        for number,surnames,names,code,phone in parsed:
            if conn.execute('SELECT 1 FROM users WHERE code=?',(code,)).fetchone():
                errors.append(f'Fila {number}: el código ya está registrado.')
                continue
            cur=conn.execute("INSERT INTO users(code,name,password,role) VALUES(?,?,?,'student')",
                             (code,f'{surnames}, {names}',generate_password_hash(code)))
            conn.execute('INSERT INTO student_profiles(user_id,surnames,names,phone) VALUES(?,?,?,?)',
                         (cur.lastrowid,surnames,names,phone))
            accepted+=1
    return accepted,errors
