# Matrícula de laboratorios

**Creado**: 2026-11-27  | **Estado**: En desarrollo

## Escenarios y pruebas

### Historia 1 — Oferta y matrícula (P1)
Un estudiante ingresa con su cuenta, filtra cursos por serie y añade horarios disponibles de distintas series. El carrito reserva cupos desde la primera selección durante tres horas o hasta el cierre de matrícula. Puede quitar opciones y confirmar sus elecciones.

**Aceptación**: no se ofrece un horario lleno; se impiden cruces y duplicados de curso; confirmar conserva las vacantes; la expiración o cierre libera reservas; las operaciones simultáneas no sobrepasan el cupo.

### Historia 2 — Administración de la oferta (P1)
El administrativo carga un Excel con hojas de horarios, revisa los bloques interpretados, completa datos, cupos y series y publica la oferta. Puede definir fechas de matrícula y rectificación. Se admiten docentes pendientes y bloques virtuales.

**Aceptación**: cada bloque muestra su origen para revisión; no se publican datos incompletos; los horarios publicados se muestran a estudiantes.

### Historia 3 — Horario y rectificación (P2)
El estudiante ve sus opciones confirmadas en su horario. Durante rectificación puede añadir, retirar o cambiar una opción; un cambio conserva la vacante anterior hasta confirmar el destino del mismo curso.

**Aceptación**: una rectificación fallida no elimina la matrícula previa; fuera de las fechas correspondientes se bloquean cambios.

### Casos límite
Cupo tomado simultáneamente; carrito vencido; matrícula cerrada; documento con datos ambiguos; docente sin asignar; cambios de horario; curso de otra serie; opción virtual; ausencia de alternativas.

## Requisitos
- FR-001: Acceso por código y contraseña, con roles de estudiante y administrativo.
- FR-002: Cargar archivos Excel, extraer horarios con celdas combinadas y revisar datos antes de publicar.
- FR-003: Administrar semestre, curso, serie, grupo, docente, modalidad, aula, horarios y cupo.
- FR-004: Mostrar opciones con vacantes, filtradas por serie; ocultar opciones llenas.
- FR-005: Reservar cupos al agregar y liberarlos al quitar, al transcurrir tres horas desde el primer grupo o al cierre.
- FR-006: Evitar simultáneamente sobrecupo, cruces y dos opciones del mismo curso.
- FR-007: Confirmar el carrito solo durante matrícula abierta y mostrar el horario personal.
- FR-008: Permitir rectificación únicamente en su período, conservando la matrícula anterior si falla el cambio.
- FR-009: Mostrar alternativas compatibles disponibles del mismo curso.
- FR-010: Permitir visualizar clases virtuales y docentes pendientes.
- FR-011: Avisar en la interfaz del plazo pendiente y su vencimiento. WhatsApp queda pendiente de proveedor y consentimiento.

### Entidades
Usuario, período, curso, laboratorio, opción de horario, reserva, matrícula e importación pendiente.

## Criterios de éxito
- SC-001: Las selecciones confirmadas aparecen con curso, horario y laboratorio en el horario personal.
- SC-002: Ninguna prueba de reservas simultáneas supera el cupo.
- SC-003: Toda reserva vencida deja de ocupar vacante al consultarse o realizar operaciones.
- SC-004: El administrativo puede revisar cada bloque extraído antes de publicación.

## Supuestos
Cada bloque importado es una opción independiente hasta que administración determine otra agrupación. Fechas en hora de Lima. El Excel de muestra es referencia y la oferta real requiere validación humana. WhatsApp no se envía sin integración configurada.

## Decisiones confirmadas en la conversación

- **Ámbito**: matrícula de laboratorios de distintos cursos de Farmacia y Bioquímica,
  accesible como aplicación web. Una persona puede seleccionar cursos de varias series;
  consultar una serie no la matricula automáticamente en sus cursos.
- **Oferta**: administración carga un archivo Excel `.xlsx` con los horarios ya
  establecidos, posiblemente repartidos en varias hojas. El archivo de ejemplo es de
  otra carrera y sirve para estudiar el formato, no como oferta real.
- **Revisión**: antes de publicar, administración revisa y corrige curso, código,
  grupo, serie, docente, laboratorio, aula, modalidad, día y horas. Define el cupo
  aplicable; el ejemplo no contiene aforos. Un docente puede quedar «Por asignar».
  Las clases virtuales también deben mostrarse identificadas como tales.
- **Opciones**: el estudiante elige una serie y ve las opciones con vacantes; puede
  agregar opciones de otras series. Una opción llena no se muestra como disponible;
  el curso sigue visible si conserva otra opción con vacante. Cada opción muestra
  vacantes y horario. No se debe matricular automáticamente en todos los bloques
  que compartan curso o grupo; la relación entre bloques requiere revisión explícita.
- **Reserva**: al agregar una opción se reserva su cupo. Quitarla libera su vacante.
  El plazo común empieza con el primer grupo y agregar más no lo reinicia. Salir de
  la página no libera las reservas; vencen a las tres horas o al cierre de matrícula,
  lo que ocurra primero. Se debe avisar del plazo al entrar y al intentar salir.
- **Confirmación y rectificación**: la selección requiere «Confirmar matrícula»
  dentro de las fechas de matrícula y antes del vencimiento. Tras confirmar, retirar,
  cambiar o agregar un curso olvidado requiere que administración abra rectificación.
  Un cambio es entre opciones del mismo curso y la plaza anterior solo se libera si
  se confirma correctamente la nueva, con vacante y sin cruce.
- **Conflictos**: si una opción se llena o se cruza con selecciones, informar el
  motivo y ofrecer alternativas disponibles y compatibles del mismo curso; si no
  existen, comunicarlo. No reservar una alternativa sin elección del estudiante.
- **Acceso**: estudiantes ingresan con código universitario y contraseña;
  administración usa cuenta y permisos distintos. El horario personal muestra las
  opciones efectivamente seleccionadas, con código, curso, horario y laboratorio.

## Criterios de aceptación adicionales

- **CA-001**: el Excel de referencia se procesa con sus hojas y celdas combinadas;
  cada bloque conserva hoja/celda de origen y queda sin publicar hasta la revisión.
- **CA-002**: un estudiante elige una opción de la serie 200 y otra compatible de la
  serie 400, visualiza ambas y no recibe matrículas adicionales por consultar oferta.
- **CA-003**: la segunda reserva conserva el vencimiento de la primera; cerrar y
  reabrir la página antes del vencimiento conserva la selección y sus vacantes.
- **CA-004**: al llegar al vencimiento o cerrar matrícula, lo primero que ocurra,
  las reservas pendientes dejan de ocupar plazas y no pueden confirmarse.
- **CA-005**: dos estudiantes compiten por la última plaza; como máximo uno la
  reserva. Una opción ocupada no se ofrece como disponible a otros estudiantes.
- **CA-006**: una selección que se cruza informa el conflicto y ofrece únicamente
  alternativas del mismo curso que tengan vacantes y no se crucen.
- **CA-007**: una rectificación fallida deja intacta la matrícula anterior; una
  rectificación correcta cambia la plaza una sola vez dentro del período autorizado.
- **CA-008**: administración puede registrar opciones virtuales y docentes sin
  asignar sin presentar inferencias del Excel como hechos confirmados.
- **CA-009**: estudiante y administrativo tienen permisos separados; un estudiante
  no puede consultar ni alterar matrículas de terceros ni operaciones administrativas.

## Pendiente de decisión

- El mecanismo de avisos por WhatsApp, su proveedor, consentimiento y alcance no
  fueron definidos. No se presupone su envío automático.
- La agrupación de varios bloques en una elección obligatoria no quedó confirmada.
  Hasta definirla, no unir automáticamente bloques solo por curso y grupo; el formato
  definitivo de la oferta requiere validación académica.
