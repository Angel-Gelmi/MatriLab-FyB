# Plan técnico: MatriLab-FyB

## Refactorización POO autorizada el 30 de noviembre de 2026

El [plan de refactorización orientada a objetos](oop-refactor.md) conserva el comportamiento y el esquema actual, e integra entidades, repositorios ABC, servicios de matrícula e importadores polimórficos en las rutas existentes. Sustituye la organización funcional de esas responsabilidades sin cambiar las decisiones de producto.

**Funcionalidad**: `002-matricula-web` | **Fecha**: 2026-11-27 | **Especificación**: [spec.md](spec.md)  
**Rama**: funcionalidad `002-matricula-web`; repositorio Git existente, rama verificada `main`, remoto `Angel-Gelmi/MatriLab-FyB`.

## Ajuste de implementación verificado — 2026-11-28

Se conserva el esquema que usa la aplicación y se amplía mediante `matrilab/db/runtime.py` y `runtime_schema.sql`. La migración es incremental, versionada, transaccional y precedida por una copia protegida. Conserva cuentas, hashes, oferta y matrículas compatibles; rechaza duplicados, sobrecupo y reservas sin carrito válido sin descartar registros. `schema.sql` y `migrations.py` contienen un esquema alternativo experimental: sus pruebas no constituyen evidencia del esquema ejecutado por la web.

Las rutas siguen en `app.py`, con servicios separados de importación de estudiantes, validación XLSX, duplicados, expiración, reportes, transición y copias. La extracción restante de rutas es una tarea de organización, no una función de usuario ya terminada. Los nombres de archivos previstos más abajo son una guía; la evidencia actual y las ubicaciones reales están en `implementation-notes.md`.

El arranque `serve.py` usa Waitress e inicia el mantenimiento periódico; el script opcional de inicio de sesión de Windows está preparado, pero no se ha instalado una tarea del sistema ni desplegado HTTPS. Las diferencias del apartado «Proyecto existente» describen el diagnóstico inicial, no el estado actual.

## Resumen

Completar la aplicación web existente en Python con Flask, plantillas HTML y SQLite, reutilizando la lectura de `.xlsx` mediante `openpyxl`. Administración prepara y publica una oferta inmutable; los estudiantes reservan, confirman y rectifican con validaciones transaccionales. Este documento planifica el trabajo: no afirma que la aplicación actual cumpla todos los requisitos.

## Contexto técnico

- **Lenguaje**: Python 3.11 o compatible; desarrollo local en Windows y PowerShell.
- **Frontend**: HTML semántico renderizado con Jinja, CSS adaptable y JavaScript mínimo para avisos y confirmaciones; los controles críticos también se validan en el servidor.
- **Backend**: Flask existente, organizado por autenticación, administración, importación, matrícula y reportes; `openpyxl` para leer y generar `.xlsx`; `tzdata` para hora de Lima; `pytest` para pruebas.
- **Datos**: SQLite en disco persistente para una instalación inicial de una sola máquina con concurrencia moderada. No usar SQLite en un disco efímero ni como archivo compartido entre máquinas. Si se requieren varias instancias o pruebas de carga superan sus límites, migrar a PostgreSQL con transacciones equivalentes antes de desplegar.
- **Despliegue**: Waitress es una opción compatible con Windows; HTTPS mediante infraestructura apropiada. El servidor de desarrollo es solo para uso local. No se elige proveedor ni se publica en esta fase.
- **Escala de referencia**: aproximadamente 50 estudiantes indicada en la conversación; no representa una garantía de capacidad. Se harán pruebas concurrentes y se documentarán los resultados reales.
- **Tiempo**: UTC en persistencia y comparaciones; entrada y presentación en `America/Lima`. El reloj del servidor es la fuente de autoridad.

## Revisión de la constitución

| Principio | Decisión y verificación |
|---|---|
| Simplicidad y SDD | Extender el proyecto existente; ejecutar Tasks y Analyze antes de Implement. No agregar funciones fuera de la especificación. |
| Roles y protección | Autorizar cada operación en servidor y comprobar titularidad, CSRF, sesiones y contraseñas con pruebas. |
| Persistencia e integridad | SQLite transaccional, claves y restricciones; pruebas de última vacante, cruces y recuperación ante fallo. |
| Reserva concurrente | Una sola transacción por operación, expiración efectiva por tiempo y tarea de limpieza independiente del regreso del estudiante. |
| Importación | Borradores trazables por hoja y celda; revisión explícita y publicación de oferta completa e inmutable. |
| UX y verificación | Español, teclado, foco, mensajes y móvil; pruebas automáticas y manuales trazadas a los requisitos. |
| Calidad y versiones | Separar responsabilidades, migraciones y pruebas; iniciar Git y acordar repositorio GitHub durante implementación, sin publicar ni enviar datos automáticamente. |

**Estado de las puertas**: el diseño puede continuar como plan, pero la constitución sigue marcada como propuesta con ratificación pendiente. La lista de calidad se revalidó después de corregir los hallazgos del análisis. Los valores numéricos de carga son hipótesis de prueba, no requisitos ya aprobados.

## Proyecto existente y decisión de estructura

- Reutilizar `app.py`: rutas Flask, CSRF, hash de contraseñas, comprobaciones iniciales y transacciones `BEGIN IMMEDIATE`, tras revisarlas y extraer sus responsabilidades gradualmente.
- Reutilizar `importer.py` como punto de partida, sin confiar automáticamente en sus inferencias. Ya recorre hojas y algunos rangos combinados; debe ampliarse y probarse ante variaciones, duplicados, sesiones virtuales y errores.
- Reutilizar y adaptar `templates/`, `static/style.css` y las pruebas de `tests/test_app.py`. Las pruebas que dependen de una ruta personal del Excel necesitan una muestra sintética portable.
- Diferencias identificadas: el esquema actual limita una opción a un solo bloque; publica opciones individualmente y permite editar tras publicar; no importa alumnos ni genera reportes; no implementa cambio/restablecimiento de contraseña; la expiración se ejecuta al recibir solicitudes; el cambio de semestre no aplica la eliminación acordada. La validación actual requiere ubicación incluso para virtual y no representa agrupación revisada. La clave de sesión se genera al arrancar si no existe configuración estable. Hay que corregir estas brechas, no considerar el prototipo listo para producción.

```text
app.py                      punto de entrada y compatibilidad durante transición
matrilab/                   módulos por responsabilidades y acceso a datos
  auth.py, admin.py, student.py
  services/                 oferta, reservas, rectificación y reportes
  imports/                  lectura de horarios y alumnos
  db/                       esquema, migraciones y transacciones
templates/                  vistas y componentes Jinja
static/                     CSS y JS mínimo
tests/                      pruebas unitarias, integración y concurrencia
specs/002-matricula-web/    especificación, plan, investigación y contratos
```

Los nombres concretos son guía para Tasks; no requieren una reescritura completa. Mantener `C:/Users/HP/Downloads/pelayofinal/matrilab.py` como referencia externa, sin convertirlo en fuente de producción ni sobrescribirlo. Antes de migrar el esquema existente, inventariar datos y preparar migración y copia recuperable; no eliminar la base actual para probar.

## Diseño de implementación

1. **Base y migración**: versionar esquema; separar estudiantes, cuentas, períodos, cursos, laboratorios, opciones y múltiples bloques. Migrar datos compatibles sin cambiar su significado, con validación y restauración probada; importaciones dudosas quedan para revisión.
2. **Acceso**: cuentas por rol, contraseñas con hash seguro, cookies `HttpOnly`/`SameSite` y `Secure` bajo HTTPS, CSRF en cambios y clave estable fuera del código. El estudiante puede cambiar su contraseña; Administración verifica presencialmente el documento de identidad y confirma la verificación antes de restablecerla al código; sin verificación no hay restablecimiento. Proteger datos y registros de auditoría. El código como contraseña inicial es predecible: aplicar límites de intentos y controles operativos, y dejar el riesgo explícito sin imponer un cambio de contraseña obligatorio contrario a la decisión del usuario.
3. **Períodos y oferta**: Administración prepara período y ventanas con validación; importa y corrige datos, establece cupos y decide qué bloques conforman cada opción. Validar duplicados y conflictos de aula/docente conocidos. Publicar la oferta completa solo cuando esté revisada; después impedir alta o edición de horarios en ella, incluso sin matrículas.
4. **Excel de horarios**: detectar hojas, cabeceras, días, filas de horas y rangos combinados; conservar texto original, hoja y coordenadas; separar campo reconocido de incierto; permitir modalidad virtual y docente pendiente. Señalar al menos coincidencias por semestre, código de curso, grupo, día e intervalo; Administración corrige, descarta o confirma opciones distintas antes de publicar. El ejemplo de otra carrera se usa exclusivamente en pruebas, no se publica como oferta real. No inventar valores ni unir bloques por coincidencia de texto. Limitar tamaño y contenido de cargas y escribir datos exportados como texto literal para evitar fórmulas no deseadas.
5. **Excel de estudiantes**: generar plantilla con apellidos, nombres, código y celular; cargar filas válidas, informar cada error y código repetido. Crear nuevas cuentas con contraseña inicial igual al código; no reemplazar contraseñas existentes. Restringir celulares a Administración y su titular.
6. **Disponibilidad y carrito**: filtrar series, mostrar vacantes y ocultar opciones llenas. Reservas vigentes y confirmadas consumen cupo. En el primer agregado guardar el vencimiento comunicado `min(inicio + 3 h, cierre original)`; los siguientes no lo extienden. El vencimiento aplicable es el mínimo entre ese valor y el cierre vigente: adelantar el cierre lo acorta, ampliarlo no lo prolonga ni reactiva reservas. Mostrar siempre el vencimiento aplicable. Si se vacía, finalizar carrito. La reserva sigue tras cerrar la página. Comprobar fechas y expiración con reloj del servidor en cada operación y consulta; ejecutar limpieza periódica en servidor para materializar vencimientos sin que vuelva el estudiante. La disponibilidad debe excluir reservas vencidas aun si la limpieza se retrasa o cae.
7. **Atomicidad y alternativas**: con `BEGIN IMMEDIATE`, dentro de la misma transacción limpiar/ignorar vencidas, leer cupos actuales, verificar todas las franjas y la unicidad estudiante/curso, escribir y confirmar; ante error hacer rollback. Separar conexiones por solicitud y gestionar `SQLITE_BUSY` con espera acotada y mensaje sin duplicar acciones. Para alternativas, consultar opciones del mismo curso con cupo y sin cruces, revalidando al seleccionarlas.
8. **Confirmación y rectificación**: confirmar el carrito completo solo antes de su vencimiento y del cierre. La propia reserva vigente ya ocupa una plaza: convertirla a confirmada no exige una vacante adicional. Tras confirmar, impedir cualquier adición, retiro o cambio salvo rectificación, aunque matrícula siga abierta; permitir matrícula inicial tardía en esa ventana. Cada adición, retiro o cambio se confirma individualmente. Para cambiar, excluir solo la matrícula de origen al comprobar cruces y, en una única transacción, adquirir destino y liberar origen; si falla, conservar origen.
9. **Interfaz y reportes**: aviso al entrar con reservas y al intentar salir por acciones que el navegador permita interceptar, más recordatorio visible del plazo. Las advertencias del navegador no garantizan aparecer ante cierres forzados; la expiración en servidor sigue siendo autoritativa. Horario semanal con todos los bloques elegidos, modalidad y ubicación. Reporte `.xlsx` bajo demanda para Administración, por curso/grupo, con apellidos, nombres y código de matrículas confirmadas, sin celular ni reservas.
10. **Cambio de semestre**: conforme a la decisión expresa del usuario, al preparar el nuevo se sustituyen horarios y se eliminan matrículas anteriores; se preservan cuentas y contraseñas. Diseñar acción administrativa explícita con vista previa de alcance, transacción y prueba de fallo, sin borrar datos durante la planificación. Conservar una copia protegida durante siete días desde la transición y eliminarla después mediante una tarea independiente del ingreso de usuarios; ensayar recuperación con datos ficticios y evitar reexponer registros eliminados en vistas o reportes ordinarios.

## Validación y entrega

- Pruebas unitarias para extracción de rangos, encabezados, virtual, campos ambiguos y conflictos de bloques; integración para roles, CSRF, creación parcial de estudiantes, cambio de contraseña y bloqueo de oferta.
- Pruebas con reloj controlado: 3 horas desde primer grupo, agregar sin reinicio, cierre anterior, límites exactos, reapertura de sesión, caída y reanudación de limpieza y disponibilidad sin acceso del estudiante.
- Concurrencia con conexiones independientes: última vacante, reserva frente a expiración, doble confirmación, cambio de grupo y rollback; reintentos y restricciones sin sobrecupo.
- Pruebas de importación con múltiples hojas y celdas combinadas, datos ilegibles, claves duplicadas y libro inválido; exportaciones comparadas con la base, sin celular ni reservas. Usar datos ficticios, sin contraseñas o teléfonos reales en repositorio.
- Recorrido manual en Windows y navegador a escritorio y móvil: teclado/foco, lector accesible, login, revisión, publicación, selección, aviso, confirmación, rectificación, exportación y cambio de semestre en base desechable. Registrar evidencias y defectos.
- Aplicar los criterios comprobables de la Historia 6 a los flujos principales y ejecutar SC-006 con cinco participantes, registrando intentos, ayuda requerida y si al menos cuatro completan el recorrido.
- Los comandos de ejecución y los escenarios están en [quickstart.md](quickstart.md). No ejecutar eliminación sobre datos reales al validar.

## Revisión posterior al diseño

La arquitectura mantiene los doce principios como objetivos; la implementación actual aún no los satisface todos. La ratificación de la constitución sigue pendiente. El uso de códigos como contraseñas iniciales/restablecidas se conserva por decisión explícita, pero representa un riesgo de acceso no autorizado y requiere controles y revisión antes de exponer la aplicación.

## Complejidad y límites

Sin capas o servicios externos obligatorios innecesarios. La limpieza periódica es necesaria para materializar el vencimiento sin acceso del estudiante; el cálculo de vigencia en cada lectura protege la disponibilidad si esa tarea se retrasa. La capacidad y seguridad de una instalación real requieren pruebas y configuración del entorno; el plan no constituye un despliegue.


## Cambio posterior confirmado: oferta sin series

Ver [oferta completa y cupo fijo de 15](change-offer-all-courses.md). Esta decision sustituye el filtro por series y el cupo configurable; las horas se conservan del Excel sin campos manuales.


## Rediseño de interfaz autorizado

El alcance, criterios UI-01 a UI-08, adaptaciones al sistema y tareas están en [frontend-redesign.md](frontend-redesign.md). Se mantienen las reglas de negocio vigentes y la ausencia de series.


## Mejoras administrativas aprobadas

Ver [decisiones, plan y tareas ADM-01 a ADM-05](admin-improvements.md). Sustituyen las horas de solo lectura y el reporte sin celulares.
