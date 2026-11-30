# Registro de implementación

## Preparación

- Se conserva el prototipo Flask, sus plantillas, el importador y la base existente. Las pruebas deben utilizar bases temporales.
- El prototipo ofrece sesiones, CSRF, carga inicial de Excel y operaciones SQLite, pero necesita migraciones, revisión y publicación de oferta completa, bloques múltiples, protección adicional de acceso y demás tareas del plan.
- Se ha creado una estructura de paquetes sin desplazar las rutas existentes y un generador de libros ficticios portátil.
- Comprobación de preparación: dependencias y paquetes importables; los libros ficticios se generan y el horario se lee con celdas combinadas y modalidad virtual. La suite existente terminó con 11 pruebas aprobadas.
- La ratificación de la constitución y el procedimiento institucional concreto de verificación de identidad siguen pendientes. No se ha autorizado utilizar datos reales.

Los resultados de cada fase y sus limitaciones se registrarán aquí conforme se completen.

## Fundamentos: avance parcial

- La conexión SQLite se comparte mediante `matrilab/db/connection.py`: cada solicitud usa una conexión propia con claves externas y espera acotada. Se proporciona un contexto de transacción inmediata que confirma o revierte ante fallos.
- Pruebas: tres casos nuevos de conexión y transacción aprobados; las once pruebas existentes siguen pasando. El esquema versionado y la migración segura aún no están implementados: la fase 2 y las fases posteriores permanecen pendientes.
- Se preparó un ejecutor genérico de migraciones con copia previa, versiones y reversión transaccional, probado con tres casos de una base ficticia. No está conectado al prototipo ni contiene todavía la migración del esquema real; se deben detener otros procesos escritores al usarlo. La protección y eliminación de copias a siete días siguen pendientes.
- Verificación conjunta posterior: `python -m pytest -q` terminó con 17 pruebas aprobadas. No se ejecutó una migración contra la base existente.

## Fundamentos: esquema en preparación

- Se añadieron pruebas de claves externas, unicidad de cuentas, series, cupos, bloques y carritos abiertos en bases temporales y con conexiones independientes. Se comprobó primero que fallaban al no existir el esquema y luego pasaron al crear el esquema inicial.
- Una prueba adicional detectó que se aceptaban horas inválidas; se ajustó el esquema para comprobar formato y rango y la prueba pasó.
- El esquema nuevo de `matrilab/db/schema.sql` está aislado del prototipo: todavía no se ha migrado la base existente ni conectado los servicios a estas tablas. Sus restricciones adicionales y la migración segura siguen pendientes; no constituye una fase terminada.
- Se probó instalar el esquema como paso versionado dentro de una transacción, conservando las tablas y cuentas anteriores. La copia de datos hacia las tablas nuevas y la integración de la aplicación siguen pendientes.
- Se comprobó que la publicación del nuevo esquema requiere opciones y al menos un bloque por opción; el docente puede permanecer sin asignación. Los 12 casos actuales de conexión, modelo y migración pasan en bases aisladas.
- Se agregó un paso experimental que copia cuentas y conserva las opciones antiguas como registros sin interpretar para revisión. Rechaza bases con opciones publicadas, carritos o matrículas para evitar una conversión incierta; aún no se conecta ni se ejecuta automáticamente. Falta una migración completa de esos casos y una interfaz que revise los registros importados.

## Reserva y cierre: correcciones sobre el prototipo

- Al crear un carrito se registra el primer límite entre tres horas y el cierre vigente. Un cambio de fechas se aplica bajo transacción: no revive reservas vencidas y un cierre adelantado no se extiende si posteriormente se amplía la fecha.
- Después de confirmar, agregar otra opción exige que esté abierta la rectificación. Se impide cambiar el semestre desde el formulario de fechas cuando existen datos, hasta implementar la transición explícita.
- Pruebas de la aplicación: escenarios de última vacante, expiración, cierre adelantado y ampliado, no reactivación y restricción posterior a confirmar. La limpieza independiente de solicitudes y la integración del esquema nuevo siguen pendientes.

## Cuentas y acceso: avances sobre el prototipo

- Se añadió plantilla Excel para estudiantes y carga con resultados por fila, perfiles y contraseñas iniciales hasheadas, sin modificar contraseñas existentes. Los códigos deben escribirse como texto si contienen ceros iniciales; también se respeta el formato numérico de ceros de Excel.
- Los estudiantes pueden cambiar voluntariamente su contraseña con la actual. Las rutas protegidas consultan el rol de la cuenta en la base y se limitan los intentos fallidos de acceso. Administración puede restablecerla al código tras confirmar la revisión presencial del documento de identidad; se registra el responsable sin almacenar el documento y se invalidan sesiones anteriores.
- Se aprobaron pruebas de carga parcial, duplicados, fórmulas, archivo inválido, inicio de sesión con la cuenta importada, permisos y contraseña. La suite completa ejecutada durante esta fase pasó 40 pruebas; el caso de inicio de sesión se verificó nuevamente tras añadirlo.
- Administración puede completar perfiles antiguos y descargar un Excel ordenado por curso y grupo con matrículas confirmadas; el archivo excluye reservas y celulares y escribe datos como texto. Si falta un perfil, el sistema solicita completarlo antes de exportar. Se verificaron permisos, contenido y tratamiento de cadenas con apariencia de fórmula.
- La limpieza tiene un comando para ejecutarse una vez y un proceso periódico independiente de las visitas. Se verificó en una base temporal sin peticiones HTTP y se probó la reversión ante fallos. Su arranque automático tras reiniciar el servidor aún requiere configuración y verificación.

## Oferta y confirmación: avance sobre el prototipo

- Administración agrupa y separa bloques explícitamente, conserva su origen y publica la oferta completa en una transacción. Una oferta publicada queda bloqueada frente a edición, agrupación e incorporación de opciones. Las pruebas verifican reversión al encontrar conflictos y muestran ambos bloques de una opción al estudiante; un cruce con cualquiera impide reservar.
- Si una opción se llena entre la consulta y la solicitud se muestran alternativas disponibles y compatibles del mismo curso, o se informa de su ausencia. La confirmación vuelve a comprobar cupos y horarios en la transacción, contando una sola vez la reserva propia y sin confirmar parcialmente ante inconsistencias.
- El lector de horarios registra los rangos combinados, conserva filas con código o detalle incompleto para revisión y rechaza libros no válidos, con fórmulas o con contenido excesivo. Se probaron ejemplos sintéticos y el archivo de referencia local; aún falta cubrir todas las estructuras ambiguas, la revisión explícita de duplicados y el aforo.
- Verificación automática: `python -m pytest -q`, 60 pruebas aprobadas, incluidas conexiones simultáneas, importación, rectificación y publicación; se usaron bases temporales.
- La base del prototipo sigue sin migrarse al esquema nuevo. La transición protegida de semestre, la purga automática de copias, el arranque automático del proceso de vencimiento y la verificación completa de accesibilidad permanecen pendientes; el sistema no está listo para producción.


## Evidencia actualizada

Ver [verificacion de continuidad del 28 de noviembre de 2026](verification-2026-11-28.md) para resultados, trazabilidad y pendientes actuales. Los apartados anteriores conservan el historial de avances.
