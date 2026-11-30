# MatriLab-FyB

Aplicación web inicial para gestionar horarios y matrícula de laboratorios de Farmacia y Bioquímica.

## Programación orientada a objetos

El temario completo está explicado en la sección «Ampliación al temario completo» de la guía: incluye propiedades con setter, privados, super, MRO, composición, operadores y exportación local JSON/pickle. Esta última se ejecuta con `python -m matrilab.agenda_archivo --help`; no cambia la matrícula ni admite pickle desde la web. El documento actualizado es `documentos/POO_Temario_Completo.docx`.

La web utiliza entidades de dominio, un servicio de matrícula, contratos abstractos de persistencia y dos importadores Excel polimórficos. La [guía de POO](documentos/Guia_POO_Web_Refactorizada.md) explica clases, objetos, encapsulamiento, ABC, herencia simple y múltiple, polimorfismo, excepciones y persistencia con sus ubicaciones reales. La [refactorización y sus pruebas](specs/002-matricula-web/oop-refactor.md) conserva la interfaz y el esquema SQLite existente.

## Iniciar en Windows

En PowerShell, desde esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app init-db
python -m flask --app app create-admin
python serve.py
```

Abre http://127.0.0.1:5000 e ingresa con el código y contraseña creados. Administración puede descargar una plantilla e importar estudiantes desde Excel. La clave de sesión se conserva en `instance/session.key`; también puede configurarse mediante `MATRILAB_SECRET` con al menos 32 caracteres. Si PowerShell bloquea la activación, se puede usar `.\.venv\Scripts\python.exe` directamente para los comandos.

## Uso

1. Establecer semestre y fechas en Administración (hora de Lima). Para reemplazar un semestre con datos, usar «Preparar nuevo semestre»: se muestra el alcance y se exige confirmación antes de guardar una copia y eliminar horarios, reservas y matrículas anteriores. Se conservan las cuentas, contraseñas y perfiles; las nuevas fechas quedan cerradas.
2. Cargar el archivo `.xlsx`; se generan borradores, incluidos bloques virtuales, con referencia a la hoja y la celda.
3. Revisar cada borrador, completar curso, grupo y demás datos; agrupar bloques únicamente si constituyen una elección conjunta. Resolver los posibles duplicados con sus orígenes, definir aforo cuando corresponda y publicar la oferta completa. Después de publicarla no se agregan ni modifican horarios. Los archivos de otro semestre quedan como borradores del semestre actual, conservando el período original en el texto de revisión; el ejemplo de otra carrera nunca debe publicarse como oferta real.
4. Los estudiantes consultan todos los cursos disponibles, sin filtro por serie, reservan las opciones elegidas y confirman antes de que transcurran tres horas desde la primera selección o cierre la matrícula. Si quitan todas las opciones y vuelven a comenzar, empieza un carrito nuevo.
5. Durante rectificación pueden retirar, agregar o cambiar el horario confirmado del mismo curso. Las opciones seleccionadas aparecen en el horario semanal.
6. Administración puede descargar la plantilla de estudiantes, importar las filas válidas y revisar los errores. Para conservar ceros iniciales, escribir el código como texto en Excel. La contraseña inicial de cada cuenta nueva es su código; cada estudiante puede cambiarla después de ingresar.
7. Administración puede descargar un reporte de matrículas confirmadas, con apellidos, nombres, código y celular, sin reservas pendientes. El libro contiene las hojas Resumen y Lista completa. Si una cuenta antigua no tiene perfil completo, debe completarse desde Administración antes de generar el reporte.

`python serve.py` inicia Waitress y el mantenimiento en el mismo proceso: ejecuta una revisión al arrancar y cada 30 segundos, sin depender de visitas. Al reiniciar la aplicación se procesan los vencimientos pendientes. `python app.py` también incluye mantenimiento, pero usa el servidor de desarrollo. Para otros servidores WSGI se debe mantener activo `python -m flask --app app cleanup-worker`. Para una sola revisión usa `python -m flask --app app expire-reservations`. Ambos comandos procesan reservas y copias vencidas. Si el equipo está apagado, la limpieza se realiza al volver a iniciar la aplicación.

En Windows puedes ejecutar `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-startup.ps1` para registrar el inicio al entrar a Windows con tu cuenta. El script no se ha ejecutado automáticamente. Para un servidor que funcione sin sesión, configura un servicio con una cuenta operativa y monitorización. No ejecutes varias copias del servidor en el mismo puerto.

No se envían avisos por WhatsApp: se requiere elegir un proveedor y configurar autorización. El aviso dentro de la página muestra el vencimiento; al intentar salir, el navegador decide si muestra su confirmación nativa. Para recuperar una contraseña, Administración verifica presencialmente el documento de identidad y confirma la verificación en el sistema antes de restablecerla al código universitario.

## Migración, copias y recuperación

La inicialización y `serve.py` usan `matrilab/db/runtime.py`, una migración incremental versionada que conserva cuentas, opciones publicadas y matrículas compatibles. Antes de modificar una base existente se guarda una copia protegida. Los datos incompatibles (por ejemplo, carritos abiertos duplicados) detienen y revierten la migración; nunca se descartan automáticamente. El esquema `ml_*` y el ejecutor experimental de `migrations.py` no se utilizan en el arranque web.

Las copias quedan en `protected-backups`, junto a la base, fuera de las rutas públicas. En Windows se restringen sus permisos a la cuenta del proceso y SYSTEM; en otros sistemas se usan permisos de propietario. Conserva la misma cuenta operativa para ejecutar y mantener la aplicación. Se eliminan automáticamente al cumplir siete días desde su creación mientras el servicio esté activo. Un fallo al crear la copia impide el cambio de semestre. No se suben bases ni copias a GitHub.

Para recuperar cuentas usa `python -m flask --app app recover-accounts`. Solicita una copia vigente y una base de destino en una carpeta **nueva**: nunca sobrescribe la base actual. La recuperación conserva cuentas y hashes, elimina la oferta y las matrículas antiguas y deja las fechas cerradas para evitar exponer registros eliminados. Verifica la base recuperada antes de configurar `MATRILAB_DB` para usarla. Este procedimiento se comprobó con datos ficticios; no se ejecutó un cambio de semestre sobre la base real.

## Pruebas

```powershell
python -m pytest -q
```

Las pruebas de navegador necesitan `python -m pip install -r requirements-dev.txt` y Microsoft Edge; se ejecutan con `python -m pytest tests/test_browser.py -q`. Para Chrome establece `MATRILAB_BROWSER=chrome`. Usan una base temporal y guardan capturas en `.test-artifacts/`, excluido de Git. Incluyen vistas de 320, 768 y 1280 píxeles, temas claro y oscuro, contraste del texto visible, teclado y aviso de salida. La prueba con cinco participantes reales sigue pendiente; no se sustituye por pruebas automáticas.

## Interfaz

La columna «Estado / qué falta» enumera los datos faltantes y problemas de cada horario, incluidos sus bloques asociados, conflictos y duplicados. «Completar horario» abre la revisión con los mismos avisos; se actualizan al guardar. El filtro «Campos pendientes» muestra los borradores que aún impiden publicar. Las horas faltantes o inválidas se corrigen en el archivo Excel y se vuelve a importar el bloque.

En «Horarios y oferta», selecciona filas o «Seleccionar esta página» y pulsa «Eliminar seleccionados». «Eliminar todos los borradores» incluye todo el semestre, incluso otras páginas o filtros. Ambas acciones abren una revisión antes de confirmar; cancelar conserva los datos. Los horarios publicados o con matrículas no se pueden eliminar por este mecanismo.

Administración tiene módulos separados de resumen, horarios y oferta, importación, laboratorios, períodos, matrículas y usuarios. El resumen usa datos del semestre vigente. La oferta permite buscar, filtrar, ordenar y consultar una agenda semanal; la vista previa de publicación valida los borradores y vuelve a comprobarlos al publicar. La edición conserva las horas del Excel y avisa si se intenta salir con cambios sin guardar.

El estudiante puede buscar cursos y consultar la ocupación, reservar y confirmar. Desde su horario personal puede imprimir únicamente las opciones confirmadas. El selector de tema conserva la preferencia en el navegador, sin almacenar datos académicos ni personales allí.

## Antes de ponerlo en producción

Configura una clave `MATRILAB_SECRET` segura, HTTPS y almacenamiento persistente; con HTTPS configura `MATRILAB_HTTPS=1` para exigir cookies seguras. Protege `instance/session.key` si usas la clave local. `serve.py` escucha por defecto en `127.0.0.1:5000`; `MATRILAB_HOST` y `MATRILAB_PORT` permiten configurarlo detrás de un proxy HTTPS. Demostraci?n gratuita: https://angel2027.pythonanywhere.com/login. Consulta DEPLOYMENT.md para sus l?mites y mantenimiento. SQLite está dirigido a una sola instalación; para varias máquinas debe migrarse a una base compartida con transacciones. La lectura conserva datos no reconocidos para revisión, pero no garantiza interpretar cualquier distribución de Excel. La contraseña inicial igual al código es predecible por decisión funcional; el cambio es voluntario y hay límites de intentos. La prueba de concurrencia usa 50 estudiantes por 10 vacantes; no es una garantía general de capacidad de producción.


La oferta estudiantil muestra todos los cursos disponibles sin filtro por serie. El cupo es 15 por grupo y las horas se conservan del Excel, sin entrada manual de inicio o fin.


## Horario interactivo desde Excel

La importacion abre la vista administrativa Horario visual: dias en columnas y horas en filas, por laboratorio/aula. Cada bloque conserva el intervalo completo de sus celdas combinadas y es una opcion independiente. Los datos ambiguos se revisan antes de publicar. Los estudiantes pulsan el bloque publicado para reservar una vacante; el carrito y Confirmar matricula se mantienen. En movil, la cuadricula permite desplazamiento horizontal dentro del horario. No se convierte la imagen en una oferta ficticia ni se publica el archivo automaticamente.


### Flujo administrativo actualizado

1. Seleccionar Excel: revisar la vista previa y confirmar el reemplazo de borradores. Cancelar conserva los datos. La oferta publicada no se reemplaza.
2. Revisar borradores: aparecen primero los problemas; corregir datos y horas conservando el origen. Confirmar aforo de al menos 15 por ambiente presencial en Laboratorios.
3. Validar oferta: revisar resumen y enlaces a los problemas.
4. Publicar: confirmar expresamente la oferta definitiva.
5. Programar inscripción: fechas de Lima, rectificación posterior a matrícula, sin superposición.

El Excel de estudiantes muestra altas y actualizaciones antes de confirmar, preservando contraseñas y matrículas. Las revisiones pertenecen al administrador que las creó, vencen a las tres horas y rechazan cambios si los datos revisados ya fueron modificados.

El importador de estudiantes acepta también listados con Código, Nombre Completo, Correo y Teléfono, con encabezados en las primeras 100 filas. Conserva correo y nombre original. La separación sugerida de apellidos y nombres puede corregirse en la revisión antes de crear cuentas.
