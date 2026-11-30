# Tareas: MatriLab-FyB

## Refactorización POO autorizada

Las tareas POO-01 a POO-06, sus dependencias y evidencia se registran en [oop-refactor.md](oop-refactor.md). Este trabajo conserva interfaz, datos y comportamiento; no da por terminadas las validaciones humanas pendientes de fases anteriores.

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
- [X] T007 [P] Escribir pruebas de restricciones y claves externas en `tests/test_models.py`, incluidas conexiones SQLite independientes.
- [X] T008 Diseñar e implementar esquema versionado en `matrilab/db/schema.sql` para Usuario, Estudiante, Período, Oferta, Curso, Laboratorio, Docente, Opción, Bloque, Importación, Carrito y Selección según `data-model.md`.
- [X] T009 Implementar en `matrilab/db/schema.sql` las restricciones: código de usuario «único como texto», rol «`admin`/`student`», serie «100/200/300/400/500», «cupo entero positivo», día «1–7» y horas «`inicio < fin`».
- [X] T010 Implementar estados y relaciones en `matrilab/db/schema.sql`: oferta «`borrador`/`publicada`»; carrito «un carrito abierto por estudiante/período»; selección «`reservada`, `confirmada`, `retirada`, `vencida`, `rectificada`»; opción con «uno o más bloques» y docente opcional.
- [X] T011 Implementar conexiones SQLite por solicitud, claves externas, `BEGIN IMMEDIATE`, rollback y espera acotada de bloqueo en `matrilab/db/connection.py`, reutilizando las garantías de `app.py`.
- [X] T012 Implementar migraciones versionadas y copia recuperable en `matrilab/db/migrations.py`, preservando cuentas y datos compatibles existentes; rechazar y reportar datos ambiguos en vez de descartarlos.
- [X] T013 Implementar configuración externa, clave estable, rutas de base y reloj UTC/hora de Lima inyectable en `matrilab/config.py` y conectar `app.py` sin introducir secretos en código.
- [X] T014 Incorporar datos de demostración ficticios optativos en `matrilab/db/seed.py`, sin publicar horarios de la otra carrera ni crear credenciales reales por defecto.
- [X] T015 Ejecutar y registrar las pruebas de migración y restauración en `specs/002-matricula-web/implementation-notes.md` usando únicamente bases temporales.

## Fase 3: Historia 5 — Acceso y períodos (P1)

**Objetivo**: Administración y Estudiante tienen acceso autorizado; se gestionan alumnos, fechas y transición de semestre.  
**Prueba independiente**: importar alumnos ficticios, ingresar por rol, cambiar/restablecer contraseña y validar fechas en una base aislada.

### Pruebas

- [X] T016 [P] [US5] Añadir pruebas de acceso, titularidad, sesión anónima y CSRF de ingreso, límites de intentos, cambio voluntario y negativa de restablecimiento sin verificación de identidad en `tests/test_auth.py`.
- [X] T017 [P] [US5] Añadir pruebas de plantilla e importación parcial de estudiantes, códigos duplicados, preservación de contraseñas y celulares en `tests/test_student_import.py`.
- [X] T018 [P] [US5] Añadir pruebas de períodos y transición atómica con eliminación de matrículas previas y conservación de cuentas en `tests/test_periods.py`.
- [X] T019 [P] [US5] Añadir pruebas de reporte Excel por curso/grupo sin celulares ni reservas en `tests/test_reports.py`.

### Implementación

- [ ] T020 [US5] Extraer inicio/cierre de sesión, autorización por rol y titularidad y CSRF de `app.py` a `matrilab/auth.py`, manteniendo el código universitario como texto y comprobando el estado del usuario en servidor.
- [X] T021 [US5] Implementar cambio voluntario y restablecimiento administrativo al código universitario con hash seguro en `matrilab/auth.py`; exigir constancia de verificación de identidad mediante el procedimiento institucional autorizado y rechazar el restablecimiento si no se verificó. No exigir cambio al primer ingreso.
- [X] T022 [US5] Implementar límites de intentos y cookies `HttpOnly`, `SameSite` y `Secure` bajo HTTPS en `matrilab/auth.py` y `matrilab/config.py`, sin guardar datos personales o contraseñas en sesión.
- [X] T023 [US5] Generar plantilla `.xlsx` con apellidos, nombres, código universitario y celular en `matrilab/imports/students.py`.
- [X] T024 [US5] Importar en `matrilab/imports/students.py` filas nuevas válidas, informar fila y causa de errores/duplicados y conservar contraseñas existentes; el código es usuario y contraseña inicial.
- [X] T025 [US5] Implementar en `matrilab/admin.py` la gestión de períodos con validación de inicio/fin y conversión UTC/Lima.
- [X] T026 [US5] Implementar en `matrilab/services/periods.py` la transición administrativa explícita: reemplazar horarios y eliminar matrículas anteriores en una transacción, conservando cuentas y hashes; ante fallo hacer rollback.
- [X] T027 [US5] Añadir en `templates/admin.html` y `templates/login.html` formularios de acceso, fechas, carga/plantilla de estudiantes, recuperación y vista previa del alcance del cambio de semestre.
- [X] T028 [US5] Generar reporte `.xlsx` bajo demanda en `matrilab/services/reports.py`, ordenado por curso y grupo con apellidos, nombres y código; excluir celulares y reservas pendientes/vencidas.
- [X] T029 [US5] Conectar la descarga autorizada del reporte y mensajes de error en `matrilab/admin.py` y `templates/admin.html`, disponible también durante matrícula.

## Fase 4: Historia 1 — Preparar la oferta (P1)

**Objetivo**: importar horarios como borradores, revisarlos y publicar la oferta completa.  
**Prueba independiente**: importar un Excel ficticio con múltiples hojas y celdas combinadas, revisar, agrupar y publicar, comprobando que la oferta publicada queda inmutable.

### Pruebas

- [X] T030 [P] [US1] Crear casos de lectura de hojas, días, horas, celdas combinadas, virtuales y campos ambiguos en `tests/test_schedule_import.py`.
- [X] T031 [P] [US1] Crear pruebas de revisión de duplicados sospechosos, sus orígenes y resolución explícita, bloques conjuntos, cupos, conflictos y publicación completa en `tests/test_offers.py`.

### Implementación

- [ ] T032 [US1] Adaptar `importer.py` a `matrilab/imports/schedules.py` para recorrer hojas y rangos combinados, conservar hoja/celda/rango y texto, e interpretar días y horas sin inventar datos.
- [X] T033 [US1] Identificar modalidad virtual y docente pendiente y marcar posibles duplicados por semestre, código de curso, grupo, día e intervalo coincidentes en `matrilab/imports/schedules.py`, con sus orígenes; permitir corregir, descartar o confirmar que son distintos antes de publicar, sin unir bloques automáticamente.
- [X] T034 [US1] Guardar importaciones y borradores trazables en `matrilab/services/imports.py`; un archivo ilegible no publica ni crea una oferta parcial.
- [X] T035 [US1] Implementar revisión de curso, código, serie, grupo, docente, laboratorio, aula, modalidad, horario y cupo en `matrilab/services/offers.py`, respetando «si se define aforo, el cupo no puede excederlo».
- [X] T036 [US1] Permitir en `matrilab/services/offers.py` agrupar bloques como opción conjunta o mantenerlos independientes y aplicar «un bloque no cruza otro de la misma opción».
- [X] T037 [US1] Validar duplicados, cruces de aula/docente conocido, ubicación coherente y docente opcional en `matrilab/services/offers.py`; informar incidencias antes de publicar.
- [X] T038 [US1] Implementar publicación transaccional de la oferta completa e impedir agregar o editar horarios publicados en `matrilab/services/offers.py` y `matrilab/admin.py`.
- [X] T039 [US1] Adaptar `templates/admin.html` y `templates/edit.html` para cargar, revisar origen y advertencias, editar, agrupar bloques y publicar la oferta completa.

## Fase 5: Historia 2 — Consultar y reservar (P1)

**Objetivo**: el estudiante consulta series y reserva opciones compatibles con plazas reales.  
**Prueba independiente**: seleccionar opciones de dos series y competir por la última plaza con dos conexiones.

### Pruebas

- [X] T040 [P] [US2] Crear pruebas de filtro de series, opciones llenas, vacantes y ausencia de reserva al consultar en `tests/test_catalog.py`.
- [X] T041 [P] [US2] Crear pruebas de concurrencia, duplicidad de curso, cruces de todos los bloques, alternativas y rechazo de nuevas selecciones tras confirmar fuera de rectificación en `tests/test_reservations.py`.

### Implementación

- [X] T042 [US2] Implementar consultas de oferta publicada por series 100–500 y vacantes vigentes en `matrilab/services/catalog.py`, ocultando opciones llenas sin ocultar cursos con otras vacantes.
- [X] T043 [US2] Implementar comparación de todos los bloques y alternativas disponibles del mismo curso en `matrilab/services/conflicts.py`; los extremos contiguos no se consideran cruces.
- [X] T044 [US2] Implementar agregar/quitar reservas bajo `BEGIN IMMEDIATE` en `matrilab/services/reservations.py`, revalidando cupo, curso y horarios en la transacción; impedir nuevas selecciones tras confirmar fuera de rectificación.
- [X] T045 [US2] Manejar vencimiento lógico y cierre al calcular vacantes en `matrilab/services/reservations.py`, incluso si la limpieza periódica se retrasa.
- [X] T046 [US2] Añadir limpieza periódica de reservas vencidas y cerradas en `matrilab/services/expiration.py`, independiente del regreso de los estudiantes y segura ante reinicios.
- [X] T047 [US2] Conectar consultas, reserva, liberación, errores de concurrencia y alternativas sin selección automática en `matrilab/student.py`.
- [X] T048 [US2] Adaptar `templates/student.html` para mostrar opciones, todos sus bloques, vacantes, filtros y alternativas cuando una opción está llena o se cruza.

## Fase 6: Historia 3 — Confirmar y consultar el horario (P1)

**Objetivo**: confirmar el carrito dentro del plazo y mostrar el horario personal.  
**Prueba independiente**: reservar, cerrar y reabrir sesión y confirmar; repetir con reloj controlado antes, en y después de los límites.

### Pruebas

- [X] T049 [P] [US3] Crear pruebas de plazo común, recarga, carrito vacío, limpieza demorada y cambio del cierre: adelantar lo acorta; ampliar no extiende el plazo comunicado ni revive reservas en `tests/test_cart_expiration.py`.
- [X] T050 [P] [US3] Crear pruebas de confirmación completa, reserva propia de la última plaza, rollback, doble solicitud y horario con múltiples bloques en `tests/test_confirmation.py`.

### Implementación

- [X] T051 [US3] Implementar en `matrilab/services/reservations.py` el carrito persistente y guardar el vencimiento comunicado `min(primera selección + 3 horas, cierre original)`; calcular el efectivo como el mínimo de ese plazo y el cierre vigente, sin reiniciarlo o revivir reservas, y cerrar el carrito al quedar vacío.
- [X] T052 [US3] Implementar confirmación atómica del carrito en `matrilab/services/enrollments.py`, contando una sola vez la reserva propia y rechazando vencimiento, cierre, cruces o cupos inválidos sin cambios parciales.
- [X] T053 [US3] Construir horario semanal propio con curso, código, grupo, todos los bloques, laboratorio/aula cuando corresponda y modalidad en `matrilab/services/timetable.py` y `templates/student.html`.
- [X] T054 [US3] Mostrar aviso al regresar y al intentar salir con reservas vigentes en `templates/student.html` y `static/reservation.js`, manteniendo el servidor como autoridad si el navegador no muestra el aviso.
- [X] T055 [US3] Conectar confirmación, reingreso y mensajes de vencimiento o cierre en `matrilab/student.py` y `templates/student.html`.

## Fase 7: Historia 4 — Rectificar (P2)

**Objetivo**: añadir, retirar o cambiar opciones de forma individual durante rectificación.  
**Prueba independiente**: intentar un cambio con destino lleno y luego uno válido; comprobar que el primero conserva la plaza original.

### Pruebas

- [X] T056 [P] [US4] Añadir pruebas de confirmación individual, ventana cerrada y primera matrícula en rectificación en `tests/test_rectification.py`.
- [X] T057 [P] [US4] Añadir pruebas de cambio atómico del mismo curso, concurrencia, cruces y rollback en `tests/test_group_change.py`.

### Implementación

- [X] T058 [US4] Implementar alta tardía, adición y retiro con confirmación individual y validación de fechas en `matrilab/services/rectification.py`.
- [X] T059 [US4] Implementar cambio de grupo del mismo curso en una transacción en `matrilab/services/rectification.py`; conservar origen ante cualquier fallo.
- [X] T060 [US4] Conectar confirmaciones y alternativas compatibles de rectificación en `matrilab/student.py` y `templates/student.html`.

## Fase 8: Calidad, verificación y entrega

- [ ] T061 [P] [US6] Adaptar `static/style.css` y `templates/base.html` a 320 y 1280 píxeles; permitir teclado, foco visible, etiquetas y errores asociados, anuncios accesibles y contraste 4,5:1 en texto normal y 3:1 en texto grande, sin depender solo del color.
- [X] T062 [P] Sustituir la dependencia de `C:/Users/HP/Downloads/Horario_laboratorios.xlsx` en `tests/test_app.py` por fixtures sintéticos portables, manteniendo una prueba opcional del ejemplo real sin publicarlo.
- [X] T063 Ejecutar la suite automática y pruebas de conexiones independientes en `tests/`; registrar resultados y corregir defectos en `specs/002-matricula-web/implementation-notes.md`.
- [ ] T064 [US6] Ejecutar los recorridos manuales de `specs/002-matricula-web/quickstart.md` en Windows, escritorio y móvil; comprobar los criterios de la Historia 6 y registrar evidencias y limitaciones del aviso de salida en `specs/002-matricula-web/implementation-notes.md`.
- [X] T065 Actualizar `README.md` con instalación, migraciones no destructivas, configuración, pruebas, limpieza periódica, reportes, recuperación y uso de datos ficticios.
- [X] T066 Documentar en `README.md` la eliminación de matrículas por semestre, copia protegida durante siete días, purga programada, restauración controlada y prueba con datos ficticios, sin ejecutar el borrado sobre datos reales.
- [X] T067 Documentar en `README.md` preparación para despliegue Windows/Waitress, HTTPS, secretos, persistencia y el riesgo del código como contraseña inicial; no publicar la aplicación.
- [ ] T068 Preparar Git local y documentación de GitHub en `README.md`, verificando que no se incluyan secretos ni datos reales; no crear repositorio remoto ni hacer push sin autorización aplicable.
- [ ] T069 Revalidar requisitos, estado de la constitución y lista de calidad en `specs/002-matricula-web/checklists/requirements.md` mediante el flujo correspondiente y registrar trazabilidad de pruebas por requisito en `specs/002-matricula-web/implementation-notes.md`.
- [X] T070 [US5] Escribir pruebas de creación y protección de la copia previa al cambio de semestre, restauración controlada con datos ficticios y eliminación al cumplir siete días, incluso sin acceso de estudiantes, en `tests/test_backups.py`.
- [X] T071 [US5] Implementar copia protegida previa a la transición, purga programada a los siete días y restauración controlada que no vuelva a exponer datos eliminados en `matrilab/services/backups.py` y `matrilab/services/periods.py`; un fallo de copia impide la transición.
- [X] T072 Escribir pruebas de límites de tamaño y contenido de XLSX, archivos malformados y exportación segura de texto que podría interpretarse como fórmula en `tests/test_excel_security.py`.
- [X] T073 Implementar los límites y validaciones de XLSX en `matrilab/imports/validation.py` y exportar campos de texto como texto literal en `matrilab/services/reports.py` y la plantilla de estudiantes.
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

## Phase 9: Convergence

- [X] T076 CRITICAL Revalidar en el servidor la existencia, estado y rol del usuario en cada operación, proteger las cuentas con límites de intentos y probar permisos y titularidad, conforme a Constitución III y VII y FR-001/020 (partial).
- [X] T077 CRITICAL Sustituir la publicación individual por una publicación transaccional de la oferta completa y rechazar edición o adición de horarios publicados, con pruebas de invariabilidad, conforme a Constitución VIII y FR-004b/005b/007 (contradicts).
- [X] T078 CRITICAL Modelar múltiples bloques por opción y permitir que Administración decida su agrupación; verificar todos los bloques en disponibilidad, horario y cruces, conforme a Constitución V y FR-005a/011/016 (missing).
- [X] T079 CRITICAL Guardar el menor plazo entre tres horas y cierre original, aplicar el cierre vigente si es anterior y evitar extensión o reactivación al ampliar fechas; comprobar los límites con reloj controlado, conforme a Constitución VI y FR-012/013a (contradicts).
- [X] T080 CRITICAL Impedir agregar cursos tras confirmar fuera de rectificación aunque la matrícula general siga abierta; probar el rechazo en servidor y su mensaje, conforme a Constitución V y FR-017 (contradicts).
- [X] T081 CRITICAL Implementar expiración efectiva en consultas y limpieza programada independiente de solicitudes y reinicios; probar liberación al límite y durante una interrupción, conforme a Constitución VI y FR-013/SC-003 (missing).
- [X] T082 CRITICAL Generar plantilla e importar estudiantes desde Excel con validación por fila, códigos como texto, contraseñas iniciales con hash y preservación de cuentas existentes, conforme a Constitución IV/VII y FR-001a/001b/001e (missing).
- [X] T083 CRITICAL Implementar cambio voluntario y restablecimiento administrativo al código tras verificación institucional de identidad, rechazando solicitudes no verificadas y probando permisos, conforme a Constitución III/VII y FR-001c/001d/001f (missing).
- [X] T084 CRITICAL Implementar transición de semestre transaccional que conserve cuentas, elimine matrículas previas y cree copia protegida purgada tras siete días; probar recuperación y fallo con datos ficticios, conforme a Constitución IV/VII y FR-002a/025 (missing).
- [X] T085 CRITICAL Diseñar y aplicar migración versionada del esquema real con copia recuperable, restricciones y reversión sin pérdida de datos compatibles; probar con una copia ficticia del prototipo y rechazar ambigüedades, conforme a Constitución IV/V/VI y plan: migración (partial).
- [X] T086 Reforzar y probar serialización, restricciones y rollback en reservas, confirmación y rectificación con conexiones independientes y solicitudes simultáneas, incluida última plaza, conforme a FR-010/011/018 y SC-002/005 (partial).
- [X] T087 Preservar y mostrar origen, texto y campos ambiguos de la extracción Excel sin omitir silenciosamente bloques no reconocidos; probar hojas y celdas combinadas variadas, conforme a FR-003/004 y SC-004 (partial).
- [X] T088 Detectar coincidencias de semestre, curso, grupo, día e intervalo entre borradores y exigir revisión explícita de cada duplicado antes de publicar, conforme a FR-004a/004c (missing).
- [X] T089 Validar campos según modalidad, admitir docente pendiente y ubicación virtual coherente y verificar que cupo respete aforo cuando corresponda, conforme a FR-005/006 (partial).
- [X] T090 Ante una selección que se llena o se cruza entre consulta y agregado, mostrar alternativas del mismo curso disponibles y compatibles sin reservarlas automáticamente; probar también ausencia de alternativas, conforme a FR-019 (partial).
- [X] T091 Implementar y probar confirmación individual de alta inicial tardía, adición, retiro y cambio durante rectificación, conservando el origen si falla el cambio, conforme a FR-017a/017b/018 y SC-005 (partial).
- [X] T092 Generar reporte Excel autorizado bajo demanda, ordenado por curso y grupo, con apellidos, nombres y código de matrículas confirmadas, excluyendo celulares y reservas, conforme a FR-023 (missing).
- [X] T093 Mostrar aviso de reservas y vencimiento al regresar y al intentar salir, con verificación del plazo en servidor y pruebas de las limitaciones del navegador, conforme a FR-014 y US3/AC2 (missing).
- [X] T094 Validar estructura y límites de contenido de archivos XLSX y exportar texto potencialmente interpretable como fórmula de forma segura; probar archivos malformados y excesivos, conforme a FR-024 (partial).
- [ ] T095 Comprobar y corregir navegación con teclado, foco, etiquetas, anuncios accesibles, contraste y vistas a 320 y 1280 píxeles; registrar evidencias, conforme a FR-021a y US6/AC1–4 (partial).
- [ ] T096 Ampliar pruebas y registrar evidencia trazable de filtro de cinco series, persistencia, expiración, permisos, importación, concurrencia, rectificación y prueba de uso con cinco participantes, conforme a Constitución X y SC-001–006 (partial).
- [X] T097 Actualizar instrucciones de ejecución, migración, limpieza, recuperación y despliegue seguro tras completar los servicios, distinguiendo prototipo y producción, conforme a plan: validación y entrega (partial).


## Evidencia de esta continuacion

Las tareas marcadas se respaldan en [verification-2026-11-28.md](verification-2026-11-28.md), con las ubicaciones reales de implementacion. Las extracciones explicitas T020/T032 y la validacion humana siguen abiertas.


## Cambio posterior confirmado: oferta sin series

Ver [oferta completa y cupo fijo de 15](change-offer-all-courses.md). Esta decision sustituye el filtro por series y el cupo configurable; las horas se conservan del Excel sin campos manuales.


## Rediseño de interfaz autorizado

El alcance, criterios UI-01 a UI-08, adaptaciones al sistema y tareas están en [frontend-redesign.md](frontend-redesign.md). Se mantienen las reglas de negocio vigentes y la ausencia de series.

## Eliminación múltiple autorizada

Implementación y pruebas BD-01 a BD-03 completadas: [selección y eliminación de borradores](bulk-delete.md). Extiende las acciones de revisión, sin permitir eliminar oferta publicada ni matrículas.

## Diagnóstico de horarios autorizado

Ver [diagnóstico por horario](offer-diagnostics.md): detalle de faltantes y errores junto a cada borrador, usando las mismas reglas de publicación.


## Horario interactivo

HT-01 a HT-03 completadas; decisiones, implementacion y evidencia en [interactive-timetable.md](interactive-timetable.md).


## Mejoras administrativas aprobadas

Ver [decisiones, plan y tareas ADM-01 a ADM-05](admin-improvements.md). Sustituyen las horas de solo lectura y el reporte sin celulares.
