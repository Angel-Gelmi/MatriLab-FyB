# MatriLab-FyB

Aplicación web inicial para gestionar horarios y matrícula de laboratorios de Farmacia y Bioquímica.

## Iniciar en Windows

En PowerShell, desde esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app init-db
python -m flask --app app create-admin
python app.py
```

Abre http://127.0.0.1:5000 e ingresa con el código y contraseña creados. El administrativo crea las cuentas de estudiantes desde la página. Si PowerShell bloquea la activación, se puede usar `.\.venv\Scripts\python.exe` directamente para los comandos.

## Uso

1. Establecer semestre y fechas en Administración (hora de Lima).
2. Cargar el archivo `.xlsx`; se generan borradores, incluidos bloques virtuales, con referencia a la hoja y la celda.
3. Revisar cada borrador, completar curso, serie, grupo, cupo y demás datos y publicarlo. Si el formato cambia, es indispensable comprobar la extracción y los bloques.
4. Los estudiantes consultan las opciones por serie, reservan las disponibles, y confirman antes de que transcurran tres horas desde la primera selección o cierre la matrícula. Si quitan todas las opciones y vuelven a comenzar, empieza un carrito nuevo.
5. Durante rectificación pueden retirar, agregar o cambiar el horario confirmado del mismo curso. Las opciones seleccionadas aparecen en el horario semanal.

Las reservas vencidas se liberan al consultar la oferta o realizar una operación. No se envían avisos por WhatsApp: se requiere elegir un proveedor y configurar autorización. El aviso dentro de la página muestra el vencimiento. No se ofrece un servicio de recuperación de contraseñas.

## Pruebas

```powershell
python -m pytest -q
```

## Antes de ponerlo en producción

Esta versión requiere revisión funcional y de seguridad antes de usar datos reales. El servidor `python app.py` es solo para pruebas locales. Configura `MATRILAB_SECRET` con un valor secreto estable, HTTPS, copias de seguridad y un servidor WSGI adecuado. SQLite requiere almacenamiento persistente y esta implementación está dirigida a una sola instancia; para varias instancias debe migrarse a una base compartida con transacciones. La lectura está adaptada al ejemplo y no garantiza interpretar archivos con otra estructura. La identificación de grupos y docentes debe revisarse manualmente. No se ha realizado una auditoría de seguridad ni una prueba de carga completa.
