# Alojamiento gratuito de MatriLab: PythonAnywhere

Estado: preparado localmente, todavía no publicado. La instalación remota debe
comenzar vacía. No se copian usuarios, Excel, claves ni matrículas locales.
El archivo render.yaml es una alternativa DE PAGO, no la opción elegida.

## Límites que hay que aceptar antes de publicar

PythonAnywhere gratuito ofrece una aplicación, un trabajador web y 512 MiB de
almacenamiento. La aplicación vence al mes: hay que renovar su vigencia desde
el panel. SQLite está disponible y sus archivos permanecen en la cuenta.

El plan gratuito nuevo no incluye tareas programadas; sus aplicaciones WSGI no
admiten hilos de fondo. Por ello no se ejecuta el mantenimiento de serve.py.
Las operaciones de matrícula conservan sus comprobaciones de vencimiento y
transacciones, pero no se garantiza la limpieza física cada 30 segundos sin
visitas, ni eliminar automáticamente copias al cumplir siete días. Esta opción
no acredita esos requisitos de producción. No abrir matrícula real hasta
resolver esa limitación o acordar expresamente el alcance de una demostración.
No se ha cambiado la lógica de la aplicación para ocultar esta diferencia.

## Paquete sin datos personales

Desde el proyecto local:

```powershell
python scripts/package_hosting.py
```

Produce dist/matrilab-hosting.zip con código, plantillas, recursos y esta guía.
Excluye instance, documentos, Excel, pruebas, Git, claves y copias de seguridad.
Los documentos originales permanecen intactos en la computadora.

## Preparación en la cuenta gratuita

1. Crear o iniciar sesión en https://www.pythonanywhere.com/ con cuenta gratuita.
2. En Files, subir el ZIP a la carpeta personal. Abrir una consola Bash:

```bash
mkdir -p ~/matrilab
unzip -n ~/matrilab-hosting.zip -d ~/matrilab
cd ~/matrilab
python3.11 -m venv ~/.virtualenvs/matrilab
source ~/.virtualenvs/matrilab/bin/activate
pip install -r requirements.txt
```

El ZIP se usa en una carpeta nueva. Para actualizaciones, respaldar la base y
revisar los cambios; no volver a inicializar datos ni usar una copia local.

3. En Web, Add a new web app, elegir dominio gratuito, Manual configuration y
Python 3.11. Configurar Virtualenv con /home/USUARIO/.virtualenvs/matrilab.
4. Sustituir el contenido del archivo WSGI del panel por lo siguiente, cambiando
USUARIO por el nombre real de la cuenta:

```python
import os
import sys

project = '/home/USUARIO/matrilab'
sys.path.insert(0, project)
os.environ['MATRILAB_DB'] = project + '/instance/matrilab.sqlite'
os.environ['MATRILAB_HTTPS'] = '1'
from wsgi import application
```

La clave de sesión se genera en instance/session.key y se conserva en el servidor.
No se debe publicar ni cambiar en cada recarga. No configurar instance como
carpeta estática. No ejecutar serve.py desde una consola para publicar la web.

5. En Bash, con el entorno virtual activado y dentro de ~/matrilab:

```bash
python -m flask --app app create-admin
```

Introducir código, nombre y contraseña privada. No ejecutar seed-demo ni subir
la base de esta computadora. Pulsar Reload en Web y habilitar Force HTTPS.
6. Abrir la URL HTTPS indicada por el panel. La URL no está disponible hasta
crear la aplicación; no debe presentarse una dirección de ejemplo como real.

## Validación remota pendiente

- Login de Administración y rechazo del acceso de Estudiante a Administración.
- Importar Excel, revisar, corregir, validar y publicar.
- Configurar períodos; comprobar reservas, confirmación y vencimiento.
- Reiniciar con Reload y comprobar que la base y las sesiones se conservan.
- Probar concurrencia real y límites de recursos antes de usar cuentas reales.
- Resolver mantenimiento sin visitas y retención automática de siete días.

La limpieza manual existente se puede ejecutar en consola, pero no sustituye
un servicio automático:

```bash
cd ~/matrilab
source ~/.virtualenvs/matrilab/bin/activate
python -m flask --app app expire-reservations
```

## Fuentes oficiales

- https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- https://help.pythonanywhere.com/pages/KindsOfDatabases/
- https://help.pythonanywhere.com/pages/Flask/
- https://help.pythonanywhere.com/pages/AsyncInWebApps/
- https://help.pythonanywhere.com/pages/ScheduledTasks/

El usuario eligi? expresamente una demostraci?n gratuita. No se certifica uso
productivo ni el mantenimiento sin visitas. El panel indica renovaci?n antes
del 30 de diciembre de 2026. HTTPS obligatorio est? habilitado en el panel; se verifica tambi?n por HTTP.

Validaci?n local previa a GitHub: 129 pruebas aprobadas y una omitida; se corrigi?
una prueba obsoleta del aviso de salida para las reservas sin recarga. Esa prueba
y el recorrido de navegador posterior aprobaron (2 pruebas). Login p?blico y CSS
responden HTTP 200; /admin sin sesi?n redirige al login. No se importaron Excel reales.
