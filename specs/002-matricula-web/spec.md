# Especificación funcional: MatriLab-FyB

**Cambio técnico autorizado el 30/11/2026:** integrar programación orientada a objetos en las operaciones reales de la web conservando interfaz, datos y reglas funcionales. Alcance y criterios en [oop-refactor.md](oop-refactor.md).

**Creado**: 2026-11-27  
**Estado**: Borrador revisado; quedan puntos para análisis posterior  
**Alcance**: aplicación web para la matrícula en laboratorios de cursos de Farmacia y Bioquímica.

## Clarifications

### Session 2026-11-27

- Q: ¿Quién decide si los bloques del mismo curso y grupo forman una sola opción o se ofrecen por separado? → A: Administración decide en cada caso antes de publicar.
- Q: ¿Cómo confirma el estudiante los cambios durante la rectificación? → A: Confirma cada cambio por separado al hacerlo.
- Q: ¿Puede Administración modificar el día, la hora o el laboratorio de un grupo con reservas o matrículas? → A: No; esos cambios se bloquean mientras existan reservas vigentes o matrículas confirmadas en el grupo.
- Q: ¿Puede matricularse por primera vez durante la rectificación quien no confirmó ningún curso en matrícula? → A: Sí, durante el período habilitado, sujeto a vacantes y compatibilidad.
- Q: ¿Qué ocurre al volver a cargar horarios? → A: Durante la preparación se crean borradores y se señalan posibles duplicados para revisión. La regla posterior aclara que no se actualiza una oferta ya publicada.
- Q: ¿Cuándo se corrigen o agregan horarios? → A: Antes de publicar la oferta. El Excel se prepara y se revisa previamente; después de publicar no se corrigen ni agregan horarios y los estudiantes se matriculan en las opciones establecidas. Esta respuesta reemplaza la propuesta anterior de actualizar horarios publicados.
- Q: ¿Cómo se crean las cuentas de estudiantes? → A: Administración carga un Excel con apellidos, nombres, código universitario y número de celular; el código se usa como usuario y contraseña inicial.
- Q: ¿Debe cambiar el estudiante su contraseña inicial? → A: No es obligatorio; puede cambiarla cuando lo decida.
- Q: ¿Cómo recupera el acceso un estudiante que olvidó su contraseña? → A: Solicita ayuda a Administración, que restablece la contraseña.
- Q: ¿Qué contraseña recibe el estudiante cuando Administración la restablece? → A: Su código universitario; después puede cambiarla voluntariamente.
- Q: ¿Cómo se verifica la identidad antes del restablecimiento? → A: Administración revisa presencialmente el documento de identidad del estudiante y confirma que realizó esa verificación.
- Q: ¿Qué ocurre si algunas filas del Excel de estudiantes contienen errores? → A: Se registran las filas válidas y se informan las filas con errores para su corrección.
- Q: ¿Qué ocurre con los datos al empezar un semestre nuevo? → A: Se reemplazan los horarios y matrículas del semestre anterior por los del nuevo; las cuentas se conservan según la aclaración posterior.
- Q: ¿Se eliminan las matrículas del semestre anterior al preparar el nuevo? → A: Sí, se eliminan y dejan de estar disponibles para consulta o generación de reportes.
- Q: ¿Qué ocurre con las copias que contienen matrículas eliminadas? → A: Se conserva una copia protegida para recuperación durante siete días y se elimina después.
- Q: ¿Qué ocurre con las cuentas y contraseñas al preparar un nuevo semestre? → A: Se conservan las cuentas de estudiantes y sus contraseñas; se renuevan los horarios y matrículas.
- Q: ¿Qué ocurre si Administración vuelve a cargar estudiantes que ya tienen cuenta? → A: Se conservan sus contraseñas, se agregan las cuentas nuevas y los registros repetidos se revisan.
- Q: ¿Qué datos tendrá el Excel de estudiantes y qué reporte necesita Administración? → A: Debe poder generarse un Excel con apellidos, nombres, código y celular para registrar estudiantes; Administración también necesita un Excel ordenado con los estudiantes matriculados para verificación.
- Q: ¿Cómo se organiza el Excel de matrículas confirmadas? → A: Por curso y grupo, con la lista de estudiantes matriculados debajo de cada grupo.
- Q: ¿Cuándo puede generarse el Excel de matrículas? → A: Administración puede generarlo cuando lo necesite, incluso durante la matrícula; esta respuesta corrige la decisión anterior de esperar al cierre.
- Q: ¿Qué datos personales incluye el reporte de matriculados? → A: Apellidos, nombres y código universitario; no incluye el número de celular.

## Escenarios de usuario y pruebas

### Historia 1 — Preparar la oferta (P1)

Administración carga los horarios establecidos en un Excel, revisa y corrige la información y publica las opciones para el semestre.

**Prueba independiente**: cargar un libro con varias hojas y celdas combinadas, revisar la oferta completa y publicarla.

**Criterios de aceptación**:

1. Dado un Excel válido, al cargarlo se muestran los datos interpretados como borrador, junto con la hoja y la ubicación de origen; ninguna opción se publica automáticamente.
2. Dado un dato ilegible, ambiguo o ausente, Administración puede corregirlo o completarlo antes de publicar; se distingue el dato pendiente de uno confirmado.
3. Administración puede definir o confirmar el cupo, indicar «docente por asignar» y distinguir una opción virtual de una presencial.
4. Si falta un dato obligatorio para publicar, se identifica el problema y la opción permanece en borrador. El docente asignado no es obligatorio.
5. Si el archivo no puede leerse, se comunica el error y no se publica una oferta parcial.
6. Administración puede agrupar bloques en una opción o dejarlos como opciones independientes; el estudiante ve todos los bloques que forman cada opción antes de elegirla.
7. Administración puede corregir o agregar opciones durante la preparación, antes de publicar la oferta. Una vez publicada, no puede modificar ni añadir horarios a esa oferta.
8. Si se carga un Excel corregido durante la preparación, el sistema señala los posibles duplicados en los borradores para que Administración los revise antes de publicar.
9. Si dos borradores coinciden en semestre, código de curso, grupo, día e intervalo de horas, se señalan como posibles duplicados, mostrando ambos orígenes. Administración los revisa y puede corregirlos, descartarlos o confirmar que son distintos antes de publicar.

### Historia 2 — Consultar y reservar (P1)

El estudiante ingresa, consulta cursos por serie y elige los horarios de laboratorio que desea, aunque pertenezcan a distintas series.

**Prueba independiente**: seleccionar un curso de la serie 200 y otro compatible de la 400, y comprobar sus vacantes y reserva.

**Criterios de aceptación**:

1. Al filtrar por una de las cinco series, el estudiante ve los cursos de esa serie con al menos una opción disponible y las vacantes por opción.
2. Consultar una serie, curso o grupo no crea reserva ni matrícula.
3. Al agregar una opción compatible con vacante se reserva una plaza; al quitarla se libera.
4. Si dos estudiantes intentan reservar la última vacante simultáneamente, como máximo uno la obtiene.
5. Si una opción se llena o se cruza antes de agregarla, se explica la causa y se muestran alternativas del mismo curso con vacante y compatibles, si existen; ninguna se reserva sin elección expresa.
6. Si no hay alternativas compatibles, se indica claramente. Una opción llena no aparece como disponible; el curso sigue visible si tiene otra opción con vacantes.
7. Tras confirmar su matrícula y fuera de rectificación, el estudiante no puede añadir otra opción aunque la matrícula general siga abierta; se informa cuándo puede hacerlo.

### Historia 3 — Confirmar y consultar el horario (P1)

El estudiante conserva temporalmente su selección y confirma la matrícula antes de que venza la reserva o cierre el período.

**Prueba independiente**: reservar opciones, cerrar y volver a abrir la página antes del vencimiento y confirmar dentro del período.

**Criterios de aceptación**:

1. El plazo de tres horas empieza al agregar el primer grupo; agregar otro no lo reinicia. Al volver antes de que venza, las reservas permanecen y se muestra el plazo restante o su fecha y hora de vencimiento.
2. Antes de intentar salir con reservas pendientes, la interfaz advierte que debe confirmar y comunica el vencimiento; al ingresar nuevamente también muestra el aviso mientras sigan vigentes.
3. Al pulsar «Confirmar matrícula» con reservas vigentes y matrícula abierta, se confirman las opciones elegidas y sus vacantes permanecen ocupadas.
4. Al cumplirse las tres horas o cerrar matrícula, lo primero que ocurra, las reservas pendientes dejan de ocupar vacantes y no se pueden confirmar. El estudiante debe esperar la fecha habilitada por Administración.
5. El horario personal confirmado muestra únicamente las opciones elegidas, con código, nombre del curso, grupo, día, horas, laboratorio o modalidad virtual y aula cuando corresponda.
6. Si el estudiante reservó la última vacante y su reserva sigue vigente, puede confirmarla; la comprobación reconoce que esa reserva ya ocupa su plaza.
7. Si Administración adelanta el cierre mientras hay carritos vigentes, se aplica el cierre anterior cuando sea más temprano. Si amplía el cierre, no se extiende el vencimiento ya comunicado ni se reactivan reservas vencidas. La hora mostrada y la aplicada coinciden.

### Historia 4 — Rectificar la matrícula (P2)

Durante el período definido por Administración, el estudiante puede quitar un curso, agregar uno olvidado, cambiar el grupo de un curso confirmado o matricularse por primera vez si no confirmó ningún curso.

**Prueba independiente**: intentar un cambio sin vacante y después uno válido dentro del período de rectificación.

**Criterios de aceptación**:

1. Tras confirmar y fuera de la rectificación, quitar, agregar o cambiar opciones confirmadas no está permitido; se informa al estudiante.
2. En rectificación puede agregarse un curso olvidado si hay vacante y no existe cruce ni matrícula activa en ese curso.
3. Un cambio solo puede dirigirse a otro grupo del mismo curso. Si el destino está lleno, se cruza o la operación falla, se conserva la matrícula y la vacante anterior.
4. Cuando el cambio se confirma correctamente, la nueva vacante queda ocupada y la anterior se libera una sola vez. Al retirar un curso se libera su vacante.
5. Cada acción de agregar, retirar o cambiar durante la rectificación requiere su propia confirmación y comunica su resultado antes de realizar otra acción.
6. Si no confirmó ningún curso durante matrícula, el estudiante puede agregar y confirmar cursos por primera vez durante rectificación, siempre que haya vacantes y no existan duplicados ni cruces.

### Historia 5 — Acceso y períodos (P1)

Administración y Estudiante acceden con cuentas distintas. Administración configura las fechas de matrícula y rectificación.

**Prueba independiente**: autenticar ambos roles y probar el acceso a funciones y matrículas ajenas.

**Criterios de aceptación**:

1. El estudiante ingresa con código universitario y contraseña; una combinación incorrecta no concede acceso.
2. El estudiante no puede usar funciones administrativas ni consultar o cambiar matrículas de otro estudiante.
3. Administración puede establecer inicio y fin de cada período y consultar las fechas registradas; un intervalo inválido no se acepta.
4. Las operaciones sujetas a plazo se rechazan fuera del intervalo correspondiente, incluso si la página estaba abierta antes del cierre.
5. Al preparar un nuevo semestre se reemplazan los horarios y se eliminan las matrículas del semestre anterior, que ya no pueden consultarse ni incluirse en reportes posteriores; las cuentas y contraseñas de estudiantes se conservan.
6. Administración puede cargar un Excel con apellidos, nombres, códigos universitarios y números de celular de los estudiantes para crear sus cuentas; el código es el usuario y la contraseña inicial.
7. Una cuenta creada mediante la carga permite ingresar usando el código como usuario y contraseña inicial; un código duplicado o un dato inválido se identifica para revisión, sin crear una cuenta duplicada.
8. El estudiante puede cambiar voluntariamente su contraseña tras ingresar; puede mantener su contraseña inicial si lo decide.
9. Si el estudiante olvida su contraseña, puede solicitar a Administración que la restablezca a su código universitario; después puede ingresar y cambiarla voluntariamente.
10. Al cargar nuevamente estudiantes, se conservan las contraseñas existentes, se agregan cuentas nuevas y se señalan los registros repetidos para revisión.
11. Administración puede generar cuando lo necesite, incluso durante la matrícula, un Excel ordenado por curso y grupo con la lista de estudiantes matriculados debajo de cada grupo. Cada estudiante figura con apellidos, nombres y código universitario, sin celular; se excluyen reservas pendientes o vencidas.
12. Administración puede generar un Excel para registrar estudiantes que incluya los campos apellidos, nombres, código universitario y celular.
13. Si el Excel de estudiantes contiene filas inválidas, se crean las cuentas nuevas válidas y se identifican las filas con errores para que Administración las corrija; las contraseñas de cuentas existentes se conservan.
14. Antes de restablecer una contraseña, Administración verifica presencialmente el documento de identidad del solicitante y confirma la verificación; si no puede verificarla, no realiza el restablecimiento.
15. La copia protegida que contiene las matrículas eliminadas se conserva durante siete días desde el cambio de semestre y se elimina después, sin depender del ingreso de un usuario. La recuperación se prueba con datos ficticios y evita volver a exponer matrículas eliminadas en consultas y reportes ordinarios.

### Historia 6 — Interfaz accesible y segura (P1)

Un estudiante o administrativo utiliza la aplicación en español desde una computadora o celular, con teclado y mensajes comprensibles.

**Prueba independiente**: completar acceso, consulta y confirmación con teclado en pantallas de escritorio y de celular.

**Criterios de aceptación**:

1. En cada flujo principal, todos los controles son accesibles mediante teclado, mantienen un orden lógico y muestran el foco visible; ninguna acción requiere exclusivamente el mouse.
2. Cada campo tiene una etiqueta asociada, los errores indican el campo o la acción y su explicación se presenta como texto; los mensajes dinámicos se anuncian a tecnologías de asistencia.
3. En ventanas de 320 y 1280 píxeles de ancho, los controles y el contenido principal son utilizables sin pérdida de información; tablas y horarios extensos pueden desplazarse dentro de su contenedor.
4. El texto normal alcanza contraste mínimo de 4.5:1 y el texto grande 3:1, medidos en sus estados habituales; el color no es la única señal de error o estado.

### Casos límite

- El carrito queda vacío al quitar el último grupo: se libera el cupo y una selección posterior inicia un nuevo plazo de tres horas.
- El cierre de matrícula ocurre antes de las tres horas; el plazo efectivo termina al cierre.
- El estudiante intenta confirmar exactamente en el vencimiento o cierre: la reserva ya no es válida.
- El estudiante intenta elegir dos opciones del mismo curso o un horario que coincide parcialmente: se rechaza y se preserva su selección anterior.
- Una opción se llena entre la consulta y el agregado: se actualiza el resultado y se proponen alternativas compatibles si existen.
- El Excel repite un código con nombres distintos, contiene texto desconocido o no identifica un grupo: se señala para revisión; no se inventan datos.
- El Excel de estudiantes contiene códigos repetidos o datos incompletos: se informa qué registros requieren corrección y no se crean cuentas duplicadas.
- Una nueva carga durante la preparación contiene posibles duplicados de borradores: se identifican para revisión sin publicar automáticamente la oferta.
- Una reserva ocupa la última vacante de su grupo: su titular aún puede confirmarla mientras siga vigente.
- Administración adelanta el cierre de matrícula o intenta ampliarlo cuando hay reservas: se aplica la regla del vencimiento comunicado y no se reactivan reservas vencidas.
- El archivo excede los límites o no es un `.xlsx` válido: se rechaza con un mensaje y sin cambios parciales de la oferta.
- Un texto importado empieza con `=`, `+`, `-` o `@`: al exportarse se conserva como texto y no se ejecuta como fórmula.
- El libro de ejemplo pertenece a otra carrera: se usa solo para comprobar el formato y no se publica como oferta real.
- Una clase virtual o un docente pendiente se identifica claramente sin impedir una publicación válida.
- Después de publicar la oferta, se rechaza la adición o modificación de horarios y se conservan la oferta y las selecciones existentes.
- Se produce un fallo al confirmar o rectificar: no quedan cambios parciales ni se pierden plazas confirmadas.

## Requisitos

### Requisitos funcionales

- **FR-001**: El sistema debe autenticar a estudiantes mediante código universitario y contraseña, y distinguir las cuentas y permisos de Administración.
- **FR-001a**: Administración debe poder cargar un Excel de estudiantes con apellidos, nombres, código universitario y número de celular para crear cuentas; el código se utiliza como usuario y contraseña inicial.
- **FR-001e**: Administración debe poder generar un Excel para registrar estudiantes con campos de apellidos, nombres, código universitario y celular.
- **FR-001b**: La carga debe registrar las filas nuevas válidas e identificar para corrección las filas con datos inválidos, incompletos o códigos repetidos, sin crear cuentas duplicadas. Al volver a cargar, debe conservar las contraseñas existentes. Las contraseñas deben almacenarse mediante hash seguro y el acceso a datos personales debe limitarse según rol y titularidad.
- **FR-001c**: El estudiante autenticado puede cambiar voluntariamente su contraseña; el sistema no exige cambiarla en el primer ingreso.
- **FR-001d**: Administración debe poder restablecer la contraseña de un estudiante que solicita recuperar el acceso a su código universitario; esta función no estará disponible para otros estudiantes y el estudiante podrá cambiar la contraseña después.
- **FR-001f**: Antes de restablecer una contraseña, Administración debe verificar presencialmente el documento de identidad del solicitante y confirmar que realizó la verificación; si no puede verificarla, debe rechazar la solicitud.
- **FR-002**: Debe permitir a Administración definir y consultar las fechas de inicio y fin de matrícula y rectificación, rechazando intervalos inválidos.
- **FR-002a**: Al preparar el nuevo semestre, el sistema debe reemplazar los horarios del semestre anterior y eliminar sus matrículas, que dejarán de estar disponibles para consulta y reportes, conservando las cuentas y contraseñas de estudiantes.
- **FR-003**: Debe aceptar un Excel `.xlsx` de horarios establecidos con varias hojas y celdas combinadas, y extraer los bloques, días, horas y datos disponibles.
- **FR-004**: Debe presentar la extracción como borrador editable, conservando hoja y ubicación de origen e indicando datos ausentes o ambiguos.
- **FR-004a**: Ante una nueva carga durante la preparación, debe señalar los posibles duplicados de borradores para revisión por Administración; no debe publicar automáticamente los datos.
- **FR-004c**: Se señalan al menos las coincidencias de semestre, código de curso, grupo, día e intervalo horario; Administración puede corregir, descartar o confirmar que son opciones distintas y debe resolver la señal antes de publicar.
- **FR-004b**: Antes de publicar, Administración puede corregir los borradores y agregar las opciones nuevas revisadas. La oferta publicada no admite correcciones ni horarios adicionales.
- **FR-005**: Administración debe poder revisar o completar curso, código, serie, grupo, docente, laboratorio, aula, modalidad, día, inicio, fin y cupo antes de publicar.
- **FR-005a**: Administración debe poder decidir antes de publicar si los bloques de un curso y grupo forman una opción conjunta o varias opciones independientes. Una opción conjunta muestra todos sus bloques y su selección los incluye a todos.
- **FR-005b**: El sistema debe impedir modificar o añadir horarios a la oferta una vez publicada, informando el motivo sin alterar la oferta ni las selecciones existentes.
- **FR-006**: La publicación requiere datos completos y válidos para identificar la opción, horario, modalidad y cupo; se permite docente pendiente y la ubicación debe ser coherente con la modalidad.
- **FR-007**: Debe distinguir la oferta publicada de los borradores y mostrar a estudiantes solo las opciones de la oferta completa revisada y publicada.
- **FR-008**: Debe permitir filtrar las series 100, 200, 300, 400 y 500 y elegir cursos de distintas series sin matricular al consultar.
- **FR-009**: Cada opción disponible debe mostrar sus vacantes; las opciones llenas no se ofrecerán como disponibles y un curso con otra opción con vacante podrá seguir apareciendo.
- **FR-010**: Agregar una opción debe reservar una vacante y quitarla debe liberarla, respetando cupos incluso ante solicitudes simultáneas.
- **FR-011**: Debe impedir reservar o confirmar opciones que se crucen, dupliquen un curso ya seleccionado o confirmado, o excedan el cupo.
- **FR-012**: El carrito debe conservarse al cerrar y reabrir la página mientras esté vigente; su plazo común es de tres horas desde la primera selección, sin reinicio al agregar más.
- **FR-013**: Las reservas pendientes deben liberarse al vencimiento del plazo o al cierre de matrícula, lo primero que ocurra, sin depender de que el estudiante vuelva a entrar.
- **FR-013a**: Si se adelanta el cierre, las reservas vigentes terminan en el nuevo cierre si es anterior; si se amplía, no se prolonga su vencimiento ya comunicado ni se reactivan reservas vencidas.
- **FR-014**: La interfaz debe avisar sobre el vencimiento al ingresar con reservas vigentes y al intentar salir con reservas pendientes.
- **FR-015**: La confirmación expresa solo debe aceptar reservas vigentes durante matrícula abierta y conservar las plazas confirmadas.
- **FR-015a**: Al confirmar, una reserva vigente cuenta como la plaza ya ocupada por su titular; una opción llena únicamente por esa reserva no puede rechazar la confirmación por falta de vacante.
- **FR-016**: El estudiante debe poder consultar su horario personal confirmado con código, curso, grupo, día, horas, laboratorio, aula cuando corresponda y modalidad.
- **FR-017**: Tras confirmar, quitar, agregar o cambiar requiere rectificación abierta; agregar exige disponibilidad y compatibilidad.
- **FR-017a**: Durante la rectificación, cada adición, retiro o cambio se confirma por separado; una acción sin confirmar no modifica la matrícula confirmada ni libera su plaza.
- **FR-017b**: Un estudiante sin cursos confirmados puede matricularse por primera vez durante la rectificación; cada curso se confirma individualmente y requiere vacante y compatibilidad.
- **FR-018**: Un cambio de grupo debe ser dentro del mismo curso y liberar la plaza anterior únicamente cuando el nuevo grupo quede confirmado correctamente.
- **FR-019**: Ante una opción llena o incompatible, debe comunicarse el motivo y ofrecer alternativas disponibles y compatibles del mismo curso cuando existan, sin reservarlas automáticamente.
- **FR-020**: Debe mantener persistentes usuarios, oferta, períodos, reservas y matrículas y proteger el acceso según rol y titularidad.
- **FR-021**: La interfaz debe estar en español, ser accesible y adaptable a celulares y computadoras.
- **FR-021a**: Los flujos principales deben cumplir los cuatro criterios comprobables de teclado, etiquetas y mensajes, tamaños de pantalla y contraste indicados en la Historia 6.
- **FR-022**: La interpretación del Excel y sus datos de otra carrera no constituyen una oferta real hasta que Administración los revise y publique para el período correspondiente.
- **FR-023**: Administración debe poder generar cuando lo necesite, incluso durante la matrícula, un Excel con las matrículas confirmadas, organizado por curso y grupo. Cada estudiante figura debajo de su grupo con apellidos, nombres y código universitario; el reporte excluye celulares y reservas pendientes o vencidas.
- **FR-024**: Las cargas deben comprobar que el archivo es `.xlsx`, imponer límites de tamaño y contenido e informar rechazos; los textos de los reportes Excel se escriben como texto, no como fórmulas.
- **FR-025**: Al eliminar matrículas del semestre anterior, se mantiene una copia protegida durante siete días para recuperación y se elimina después; la eliminación de la copia no depende de que un usuario ingrese.

### Reglas de negocio

- **RN-01**: El vencimiento comunicado es el primer instante entre tres horas desde la primera selección y el cierre vigente al reservar. El vencimiento efectivo es el primero entre ese plazo comunicado y el cierre actual; una ampliación no lo prolonga. Los límites finales son excluyentes.
- **RN-02**: Las reservas vigentes y las matrículas confirmadas ocupan cupo; una reserva retirada o vencida no lo ocupa.
- **RN-03**: El estudiante elige opciones; consultar no implica reservar ni confirmar.
- **RN-04**: La rectificación solo se realiza dentro del período habilitado por Administración; permite modificar matrículas confirmadas y también matricularse por primera vez a quien no confirmó cursos.
- **RN-05**: Un cambio fallido conserva íntegramente la plaza anterior; un cambio exitoso la libera al confirmar la nueva.
- **RN-05a**: Cada adición, retiro o cambio durante la rectificación se confirma individualmente.
- **RN-06**: Administración decide en cada caso, antes de publicar, si los bloques forman una opción conjunta o alternativas independientes. No se agrupan automáticamente solo por compartir curso y grupo; una opción conjunta incluye todos sus bloques al seleccionarla.
- **RN-07**: WhatsApp es una posibilidad sin integración aprobada; proveedor, consentimiento y forma de envío no están definidos.
- **RN-08**: La oferta se revisa y corrige antes de publicarse; una vez publicada no se modifican ni se agregan horarios a esa oferta.
- **RN-09**: Durante la preparación, una nueva carga produce borradores cuyos posibles duplicados se someten a revisión administrativa antes de publicar.

### Entidades clave

- **Usuario**: identidad y rol; el estudiante tiene apellidos, nombres, código universitario, credenciales de acceso y número de celular para comunicaciones autorizadas.
- **Período académico**: semestre y ventanas de matrícula y rectificación.
- **Curso**: código, nombre y serie.
- **Laboratorio o ubicación**: identificación, aula y aforo cuando esté definido.
- **Opción de horario**: curso, grupo, docente asignado o pendiente, modalidad, ubicación, bloques, cupo y estado de publicación.
- **Importación y borrador**: archivo, datos interpretados, origen y correcciones revisables.
- **Carrito y reserva**: estudiante, opciones seleccionadas, inicio, vencimiento y estado de las vacantes reservadas.
- **Matrícula y rectificación**: opciones confirmadas del estudiante y cambios o retiros en el período.

## Criterios de éxito

- **SC-001**: En una prueba con opciones de las cinco series, el estudiante puede filtrar cada serie y confirmar una selección compatible de al menos dos series diferentes.
- **SC-002**: En las pruebas del último cupo, ninguna combinación de solicitudes simultáneas produce más reservas y matrículas vigentes que el cupo definido.
- **SC-003**: El 100 % de las reservas de prueba dejan de ocupar cupo al primer límite aplicable y no pueden confirmarse después de ese límite.
- **SC-004**: Administración puede revisar, corregir y publicar cada campo obligatorio de una muestra con varias hojas y celdas combinadas, conservando su origen.
- **SC-005**: En todos los escenarios de prueba de rectificación fallida se conserva la plaza anterior; en los exitosos el horario refleja la nueva opción.
- **SC-006**: En una prueba de uso, al menos 4 de 5 participantes pueden consultar vacantes, elegir opciones compatibles y confirmar sin ayuda.

## Supuestos y límites

- El Excel proporcionado de otra carrera sirve como referencia de formato, no como datos oficiales.
- Los horarios del Excel ya están definidos; el sistema arma el horario personal a partir de las opciones elegidas.
- El plazo de una semana y los uno o dos días para completar el Excel son ejemplos de organización, no duraciones obligatorias del sistema.
- Las fechas se muestran en hora de Lima. Administración confirma el cupo y revisa la interpretación antes de publicar.
- Un carrito que queda vacío se cierra; una nueva primera selección inicia un plazo nuevo.
- Los avisos de WhatsApp no forman parte de una integración aprobada para esta especificación.
- El número de celular puede servir para comunicaciones futuras; su registro no autoriza por sí solo el envío por WhatsApp ni define proveedor o consentimiento.
- El enlace de conversación facilitado no pudo leerse mediante la herramienta disponible; se usaron el historial visible y las reglas suministradas directamente.


## Cambio posterior confirmado: oferta sin series

Ver [oferta completa y cupo fijo de 15](change-offer-all-courses.md). Esta decision sustituye el filtro por series y el cupo configurable; las horas se conservan del Excel sin campos manuales.


## Rediseño de interfaz autorizado

El alcance, criterios UI-01 a UI-08, adaptaciones al sistema y tareas están en [frontend-redesign.md](frontend-redesign.md). Se mantienen las reglas de negocio vigentes y la ausencia de series.


## Mejoras administrativas aprobadas

Ver [decisiones, plan y tareas ADM-01 a ADM-05](admin-improvements.md). Sustituyen las horas de solo lectura y el reporte sin celulares.
