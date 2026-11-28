# Tareas: MatriLab-FyB

**Entrada**: [especificación](spec.md), [plan](plan.md), [modelo](data-model.md), [contratos](contracts/web.md), [investigación](research.md) y [guía](quickstart.md).  
**Convención**: cada tarea lleva ID, archivo y, en las fases de historia, identificador `[USn]`. `[P]` indica que puede ejecutarse en paralelo con otras tareas del mismo grupo una vez cumplidas sus dependencias; no implica autorización para crear agentes.

**Reutilización**: conservar y adaptar `app.py`, `importer.py`, `templates/`, `static/style.css` y `tests/test_app.py`. El prototipo ya tiene Flask, sesiones, CSRF, reservas básicas y lectura parcial de Excel; las tareas permanecen abiertas hasta verificar cada requisito actualizado. No editar `C:/Users/HP/Downloads/pelayofinal/matrilab.py` ni borrar la base existente para probar.

## Fase 1: Preparación

- [X] T001 Revisar `app.py`, `importer.py`, `templates/`, `static/` y `tests/test_app.py` frente a `specs/002-matricula-web/spec.md` y anotar reutilización y diferencias en `specs/002-matricula-web/implementation-notes.md`.
- [X] T002 Preparar paquetes `matrilab/__init__.py`, `matrilab/services/__init__.py`, `matrilab/imports/__init__.py` y `matrilab/db/__init__.py` sin romper el arranque existente de `app.py`.
- [X] T003 Revisar dependencias Python 3.11, Flask, openpyxl, tzdata y pytest en `requirements.txt`, manteniendo instalación local compatible con Windows.
- [X] T004 [P] Preparar datos ficticios portables y generadores de Excel de prueba en `tests/fixtures/generators.py`; no incluir datos personales ni depender de `Downloads`.
- [X] T005 [P] Revisar `.gitignore` para excluir `.venv/`, `instance/`, bases, secretos, archivos temporales y datos privados sin excluir el código ni los documentos de Spec Kit.

## Fase 2: Fundamentos y persistencia

**Objetivo**: establecer esquema versionado, transacciones y datos aislados antes de las historias. Las pruebas críticas se escriben primero y se verifica que fallen por la funcionalidad faltante.

- [X] T006 [P] Escribir pruebas de migración, reversión ante fallo y conservación de cuentas en `tests/test_migrations.py`, usando una copia ficticia de la estructura existente.
- [ ] T007 [P] Escribir pruebas de restricciones y claves externas en `tests/test_models.py`, incluidas conexiones SQLite independientes.
- [ ] T008 Diseñar e implementar esquema versionado en `matrilab/db/schema.sql` para Usuario, Estudiante, Período, Oferta, Curso, Laboratorio, Docente, Opción, Bloque, Importación, Carrito y Selección según `data-model.md`.
- [ ] T009 Implementar en `matrilab/db/schema.sql` las restricciones: código de usuario «único como texto», rol «`admin`/`student`», serie «100/200/300/400/500», «cupo entero positivo», día «1–7» y horas «`inicio < fin`».
- [ ] T010 Implementar estados y relaciones en `matrilab/db/schema.sql`: oferta «`borrador`/`publicada`»; carrito «un carrito abierto por estudiante/período»; selección «`reservada`, `confirmada`, `retirada`, `vencida`, `rectificada`»; opción con «uno o más bloques» y docente opcional.
- [X] T011 Implementar conexiones SQLite por solicitud, claves externas, `BEGIN IMMEDIATE`, rollback y espera acotada de bloqueo en `matrilab/db/connection.py`, reutilizando las garantías de `app.py`.
- [ ] T012 Implementar migraciones versionadas y copia recuperable en `matrilab/db/migrations.py`, preservando cuentas y datos compatibles existentes; rechazar y reportar datos ambiguos en vez de descartarlos.
- [ ] T013 Implementar configuración externa, clave estable, rutas de base y reloj UTC/hora de Lima inyectable en `matrilab/config.py` y conectar `app.py` sin introducir secretos en código.
- [ ] T014 Incorporar datos de demostración ficticios optativos en `matrilab/db/seed.py`, sin publicar horarios de la otra carrera ni crear credenciales reales por defecto.
- [ ] T015 Ejecutar y registrar las pruebas de migración y restauración en `specs/002-matricula-web/implementation-notes.md` usando únicamente bases temporales.

## Fase 3: Historia 5 — Acceso y períodos (P1)

**Objetivo**: Administración y Estudiante tienen acceso autorizado; se gestionan alumnos, fechas y transición de semestre.  
**Prueba independiente**: importar alumnos ficticios, ingresar por rol, cambiar/restablecer contraseña y validar fechas en una base aislada.

### Pruebas

- [ ] T016 [P] [US5] Añadir pruebas de acceso, titularidad, sesión anónima y CSRF de ingreso, límites de intentos, cambio voluntario y negativa de restablecimiento sin verificación de identidad en `tests/test_auth.py`.
- [ ] T017 [P] [US5] Añadir pruebas de plantilla e importación parcial de estudiantes, códigos duplicados, preservación de contraseñas y celulares en `tests/test_student_import.py`.
- [ ] T018 [P] [US5] Añadir pruebas de períodos y transición atómica con eliminación de matrículas previas y conservación de cuentas en `tests/test_periods.py`.
- [ ] T019 [P] [US5] Añadir pruebas de reporte Excel por curso/grupo sin celulares ni reservas en `tests/test_reports.py`.

### Implementación

- [ ] T020 [US5] Extraer inicio/cierre de sesión, autorización por rol y titularidad y CSRF de `app.py` a `matrilab/auth.py`, manteniendo el código universitario como texto y comprobando el estado del usuario en servidor.
- [ ] T021 [US5] Implementar cambio voluntario y restablecimiento administrativo al código universitario con hash seguro en `matrilab/auth.py`; exigir constancia de verificación de identidad mediante el procedimiento institucional autorizado y rechazar el restablecimiento si no se verificó. No exigir cambio al primer ingreso.
- [ ] T022 [US5] Implementar límites de intentos y cookies `HttpOnly`, `SameSite` y `Secure` bajo HTTPS en `matrilab/auth.py` y `matrilab/config.py`, sin guardar datos personales o contraseñas en sesión.
- [ ] T023 [US5] Generar plantilla `.xlsx` con apellidos, nombres, código universitario y celular en `matrilab/imports/students.py`.
- [ ] T024 [US5] Importar en `matrilab/imports/students.py` filas nuevas válidas, informar fila y causa de errores/duplicados y conservar contraseñas existentes; el código es usuario y contraseña inicial.
- [ ] T025 [US5] Implementar en `matrilab/admin.py` la gestión de períodos con validación de inicio/fin y conversión UTC/Lima.
- [ ] T026 [US5] Implementar en `matrilab/services/periods.py` la transición administrativa explícita: reemplazar horarios y eliminar matrículas anteriores en una transacción, conservando cuentas y hashes; ante fallo hacer rollback.
- [ ] T027 [US5] Añadir en `templates/admin.html` y `templates/login.html` formularios de acceso, fechas, carga/plantilla de estudiantes, recuperación y vista previa del alcance del cambio de semestre.
- [ ] T028 [US5] Generar reporte `.xlsx` bajo demanda en `matrilab/services/reports.py`, ordenado por curso y grupo con apellidos, nombres y código; excluir celulares y reservas pendientes/vencidas.
- [ ] T029 [US5] Conectar la descarga autorizada del reporte y mensajes de error en `matrilab/admin.py` y `templates/admin.html`, disponible también durante matrícula.

## Fase 4: Historia 1 — Preparar la oferta (P1)

**Objetivo**: importar horarios como borradores, revisarlos y publicar la oferta completa.  
**Prueba independiente**: importar un Excel ficticio con múltiples hojas y celdas combinadas, revisar, agrupar y publicar, comprobando que la oferta publicada queda inmutable.

### Pruebas

- [ ] T030 [P] [US1] Crear casos de lectura de hojas, días, horas, celdas combinadas, virtuales y campos ambiguos en `tests/test_schedule_import.py`.
- [ ] T031 [P] [US1] Crear pruebas de revisión de duplicados sospechosos, sus orígenes y resolución explícita, bloques conjuntos, cupos, conflictos y publicación completa en `tests/test_offers.py`.

### Implementación

- [ ] T032 [US1] Adaptar `importer.py` a `matrilab/imports/schedules.py` para recorrer hojas y rangos combinados, conservar hoja/celda/rango y texto, e interpretar días y horas sin inventar datos.
- [ ] T033 [US1] Identificar modalidad virtual y docente pendiente y marcar posibles duplicados por semestre, código de curso, grupo, día e intervalo coincidentes en `matrilab/imports/schedules.py`, con sus orígenes; permitir corregir, descartar o confirmar que son distintos antes de publicar, sin unir bloques automáticamente.
- [ ] T034 [US1] Guardar importaciones y borradores trazables en `matrilab/services/imports.py`; un archivo ilegible no publica ni crea una oferta parcial.
- [ ] T035 [US1] Implementar revisión de curso, código, serie, grupo, docente, laboratorio, aula, modalidad, horario y cupo en `matrilab/services/offers.py`, respetando «si se define aforo, el cupo no puede excederlo».
- [ ] T036 [US1] Permitir en `matrilab/services/offers.py` agrupar bloques como opción conjunta o mantenerlos independientes y aplicar «un bloque no cruza otro de la misma opción».
- [ ] T037 [US1] Validar duplicados, cruces de aula/docente conocido, ubicación coherente y docente opcional en `matrilab/services/offers.py`; informar incidencias antes de publicar.
- [ ] T038 [US1] Implementar publicación transaccional de la oferta completa e impedir agregar o editar horarios publicados en `matrilab/services/offers.py` y `matrilab/admin.py`.
- [ ] T039 [US1] Adaptar `templates/admin.html` y `templates/edit.html` para cargar, revisar origen y advertencias, editar, agrupar bloques y publicar la oferta completa.

## Fase 5: Historia 2 — Consultar y reservar (P1)

**Objetivo**: el estudiante consulta series y reserva opciones compatibles con plazas reales.  
**Prueba independiente**: seleccionar opciones de dos series y competir por la última plaza con dos conexiones.

### Pruebas

- [ ] T040 [P] [US2] Crear pruebas de filtro de series, opciones llenas, vacantes y ausencia de reserva al consultar en `tests/test_catalog.py`.
- [ ] T041 [P] [US2] Crear pruebas de concurrencia, duplicidad de curso, cruces de todos los bloques, alternativas y rechazo de nuevas selecciones tras confirmar fuera de rectificación en `tests/test_reservations.py`.

### Implementación

- [ ] T042 [US2] Implementar consultas de oferta publicada por series 100–500 y vacantes vigentes en `matrilab/services/catalog.py`, ocultando opciones llenas sin ocultar cursos con otras vacantes.
- [ ] T043 [US2] Implementar comparación de todos los bloques y alternativas disponibles del mismo curso en `matrilab/services/conflicts.py`; los extremos contiguos no se consideran cruces.
- [ ] T044 [US2] Implementar agregar/quitar reservas bajo `BEGIN IMMEDIATE` en `matrilab/services/reservations.py`, revalidando cupo, curso y horarios en la transacción; impedir nuevas selecciones tras confirmar fuera de rectificación.
- [ ] T045 [US2] Manejar vencimiento lógico y cierre al calcular vacantes en `matrilab/services/reservations.py`, incluso si la limpieza periódica se retrasa.
- [ ] T046 [US2] Añadir limpieza periódica de reservas vencidas y cerradas en `matrilab/services/expiration.py`, independiente del regreso de los estudiantes y segura ante reinicios.
- [ ] T047 [US2] Conectar consultas, reserva, liberación, errores de concurrencia y alternativas sin selección automática en `matrilab/student.py`.
- [ ] T048 [US2] Adaptar `templates/student.html` para mostrar opciones, todos sus bloques, vacantes, filtros y alternativas cuando una opción está llena o se cruza.

## Fase 6: Historia 3 — Confirmar y consultar el horario (P1)

**Objetivo**: confirmar el carrito dentro del plazo y mostrar el horario personal.  
**Prueba independiente**: reservar, cerrar y reabrir sesión y confirmar; repetir con reloj controlado antes, en y después de los límites.

### Pruebas

- [ ] T049 [P] [US3] Crear pruebas de plazo común, recarga, carrito vacío, limpieza demorada y cambio del cierre: adelantar lo acorta; ampliar no extiende el plazo comunicado ni revive reservas en `tests/test_cart_expiration.py`.
- [ ] T050 [P] [US3] Crear pruebas de confirmación completa, reserva propia de la última plaza, rollback, doble solicitud y horario con múltiples bloques en `tests/test_confirmation.py`.

### Implementación

- [ ] T051 [US3] Implementar en `matrilab/services/reservations.py` el carrito persistente y guardar el vencimiento comunicado `min(primera selección + 3 horas, cierre original)`; calcular el efectivo como el mínimo de ese plazo y el cierre vigente, sin reiniciarlo o revivir reservas, y cerrar el carrito al quedar vacío.
- [ ] T052 [US3] Implementar confirmación atómica del carrito en `matrilab/services/enrollments.py`, contando una sola vez la reserva propia y rechazando vencimiento, cierre, cruces o cupos inválidos sin cambios parciales.
- [ ] T053 [US3] Construir horario semanal propio con curso, código, grupo, todos los bloques, laboratorio/aula cuando corresponda y modalidad en `matrilab/services/timetable.py` y `templates/student.html`.
- [ ] T054 [US3] Mostrar aviso al regresar y al intentar salir con reservas vigentes en `templates/student.html` y `static/reservation.js`, manteniendo el servidor como autoridad si el navegador no muestra el aviso.
- [ ] T055 [US3] Conectar confirmación, reingreso y mensajes de vencimiento o cierre en `matrilab/student.py` y `templates/student.html`.

## Fase 7: Historia 4 — Rectificar (P2)

**Objetivo**: añadir, retirar o cambiar opciones de forma individual durante rectificación.  
**Prueba independiente**: intentar un cambio con destino lleno y luego uno válido; comprobar que el primero conserva la plaza original.

### Pruebas

- [ ] T056 [P] [US4] Añadir pruebas de confirmación individual, ventana cerrada y primera matrícula en rectificación en `tests/test_rectification.py`.
- [ ] T057 [P] [US4] Añadir pruebas de cambio atómico del mismo curso, concurrencia, cruces y rollback en `tests/test_group_change.py`.

### Implementación

- [ ] T058 [US4] Implementar alta tardía, adición y retiro con confirmación individual y validación de fechas en `matrilab/services/rectification.py`.
- [ ] T059 [US4] Implementar cambio de grupo del mismo curso en una transacción en `matrilab/services/rectification.py`; conservar origen ante cualquier fallo.
- [ ] T060 [US4] Conectar confirmaciones y alternativas compatibles de rectificación en `matrilab/student.py` y `templates/student.html`.

## Fase 8: Calidad, verificación y entrega

- [ ] T061 [P] [US6] Adaptar `static/style.css` y `templates/base.html` a 320 y 1280 píxeles; permitir teclado, foco visible, etiquetas y errores asociados, anuncios accesibles y contraste 4,5:1 en texto normal y 3:1 en texto grande, sin depender solo del color.
- [ ] T062 [P] Sustituir la dependencia de `C:/Users/HP/Downloads/Horario_laboratorios.xlsx` en `tests/test_app.py` por fixtures sintéticos portables, manteniendo una prueba opcional del ejemplo real sin publicarlo.
- [ ] T063 Ejecutar la suite automática y pruebas de conexiones independientes en `tests/`; registrar resultados y corregir defectos en `specs/002-matricula-web/implementation-notes.md`.
- [ ] T064 [US6] Ejecutar los recorridos manuales de `specs/002-matricula-web/quickstart.md` en Windows, escritorio y móvil; comprobar los criterios de la Historia 6 y registrar evidencias y limitaciones del aviso de salida en `specs/002-matricula-web/implementation-notes.md`.
- [ ] T065 Actualizar `README.md` con instalación, migraciones no destructivas, configuración, pruebas, limpieza periódica, reportes, recuperación y uso de datos ficticios.
- [ ] T066 Documentar en `README.md` la eliminación de matrículas por semestre, copia protegida durante siete días, purga programada, restauración controlada y prueba con datos ficticios, sin ejecutar el borrado sobre datos reales.
- [ ] T067 Documentar en `README.md` preparación para despliegue Windows/Waitress, HTTPS, secretos, persistencia y el riesgo del código como contraseña inicial; no publicar la aplicación.
- [ ] T068 Preparar Git local y documentación de GitHub en `README.md`, verificando que no se incluyan secretos ni datos reales; no crear repositorio remoto ni hacer push sin autorización aplicable.
- [ ] T069 Revalidar requisitos, estado de la constitución y lista de calidad en `specs/002-matricula-web/checklists/requirements.md` mediante el flujo correspondiente y registrar trazabilidad de pruebas por requisito en `specs/002-matricula-web/implementation-notes.md`.
- [ ] T070 [US5] Escribir pruebas de creación y protección de la copia previa al cambio de semestre, restauración controlada con datos ficticios y eliminación al cumplir siete días, incluso sin acceso de estudiantes, en `tests/test_backups.py`.
- [ ] T071 [US5] Implementar copia protegida previa a la transición, purga programada a los siete días y restauración controlada que no vuelva a exponer datos eliminados en `matrilab/services/backups.py` y `matrilab/services/periods.py`; un fallo de copia impide la transición.
- [ ] T072 Escribir pruebas de límites de tamaño y contenido de XLSX, archivos malformados y exportación segura de texto que podría interpretarse como fórmula en `tests/test_excel_security.py`.
- [ ] T073 Implementar los límites y validaciones de XLSX en `matrilab/imports/validation.py` y exportar campos de texto como texto literal en `matrilab/services/reports.py` y la plantilla de estudiantes.
- [ ] T074 [US6] Realizar la prueba de usabilidad SC-006 con al menos cinco participantes: al menos cuatro completan el recorrido previsto sin ayuda; registrar método y resultados en `specs/002-matricula-web/implementation-notes.md`.
- [ ] T075 Revisar la cobertura de cada requisito y criterio de aceptación, incluidos seguridad y límites temporales, enlazando evidencia verificable a `specs/002-matricula-web/implementation-notes.md`.

## Dependencias y orden

- Preparación → fundamentos → US5 (roles, cuentas y períodos) → US1 (oferta) → US2 (consulta y reservas) → US3 (confirmación) → US4 (rectificación) → calidad.
- US1 puede probarse con un administrativo ficticio después de fundamentos; US2 necesita oferta publicada; US3 necesita carrito; US4 necesita opciones y matrículas confirmadas. Las pruebas de cada historia se escriben antes de su implementación.
- El reporte T028 usa datos del esquema preparado en fundamentos; su prueba independiente puede usar matrículas ficticias sin depender de la interfaz de US3.
- T070 precede a T071; ambas completan T026 antes de usar la transición con datos reales. T072 precede a T073; T074 requiere la interfaz implementada. Ejecutar T063 y T069 nuevamente después de completar T070–T075.
- En cada fase, tareas `[P]` de prueba o documentación con archivos distintos pueden realizarse simultáneamente una vez que existan sus dependencias; tareas que toquen el mismo archivo se ejecutan secuencialmente.

## Ejemplos de trabajo paralelo

- Fundamentos: T006 y T007 prueban migraciones y restricciones en archivos distintos.
- US5: T016–T019 diseñan pruebas separadas; T023–T029 se realizan después de la infraestructura y pruebas correspondientes.
- US1: T030 y T031 preparan pruebas de lectura y publicación por separado; T032–T039 respetan la secuencia de importación y publicación.
- US2: T040 y T041 preparan pruebas de catálogo y reservas por separado; T042–T048 dependen de oferta y acceso.
- US3: T049 y T050 preparan pruebas de expiración y confirmación por separado; T051–T055 dependen del servicio de reservas.
- US4: T056 y T057 preparan pruebas de rectificación y cambio por separado; T058–T060 se ejecutan después de las reservas y matrícula.

## Estrategia de entrega

El mínimo demostrable incluye fundamentos, acceso (US5), publicación revisada (US1), consulta y reserva (US2) y confirmación/horario (US3); US4 completa la rectificación acordada. No afirmar que la aplicación está terminada o lista para datos reales hasta ejecutar las pruebas, completar las tareas y revisar los riesgos de seguridad y despliegue.
