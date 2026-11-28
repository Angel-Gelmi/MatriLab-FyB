# Investigación y decisiones técnicas

## Aplicación web y Windows

- **Decisión**: conservar Python, Flask, Jinja y CSS; despliegue Windows de una instancia con Waitress detrás de HTTPS si se adopta ese entorno.
- **Motivo**: ya existe un prototipo Flask; Waitress admite Windows. El servidor de desarrollo no es una solución de producción. [Documentación oficial de Flask: Waitress](https://flask.palletsprojects.com/en/stable/deploying/waitress/).
- **Alternativas**: frontend separado y API independiente añadirían infraestructura no necesaria para el alcance inicial; no se descartan para una necesidad futura.

## Excel

- **Decisión**: `openpyxl` para leer y generar `.xlsx`, con revisión y trazabilidad por hoja/celda; formatos no reconocidos se marcan para corrección.
- **Motivo**: una celda combinada conserva el valor en la esquina superior izquierda y las demás pueden estar vacías; sus rangos deben interpretarse junto con las filas de horas. [Documentación oficial de openpyxl](https://openpyxl.readthedocs.io/en/stable/editing_worksheets.html#merge-unmerge-cells).
- **Alternativas**: lectura tabular directa perdería la estructura visual del ejemplo; PDF/OCR no está dentro del alcance confirmado.

## Concurrencia y persistencia

- **Decisión**: SQLite persistente en una máquina, transacciones breves `BEGIN IMMEDIATE`, restricciones de unicidad y revalidación en cada escritura. Usar el instante de vencimiento en las consultas, además de una limpieza periódica.
- **Motivo**: SQLite admite lectores concurrentes y un solo escritor; la reserva de escritura temprana permite serializar la comprobación y la actualización de plazas. [Documentación oficial de transacciones SQLite](https://www.sqlite.org/lang_transaction.html).
- **Alternativas**: un bloqueo en memoria no protege múltiples procesos ni reinicios; PostgreSQL es opción si se requieren múltiples instancias o la carga excede SQLite, no requisito inicial.

## Autenticación y seguridad

- **Decisión**: sesiones firmadas con clave persistente externa, hash seguro de contraseñas, CSRF, autorización por rol y titularidad, cookies seguras bajo HTTPS, límites de intentos y registros sin datos sensibles.
- **Motivo**: protege los flujos existentes; la decisión del usuario de usar el código como contraseña inicial o restablecida es predecible y permanece como riesgo operativo. [Consideraciones de seguridad de Flask](https://flask.palletsprojects.com/en/stable/web-security/).
- **Alternativas**: cambio obligatorio de contraseña contradice la decisión confirmada; se mantiene como opción voluntaria. Un servicio externo de autenticación no fue solicitado.

## Publicación, vencimiento y semestre

- **Decisión**: oferta completa revisada e inmutable tras publicación; vencimiento efectivo calculado por servidor y limpieza programada independiente; transición de semestre administrativa y transaccional.
- **Motivo**: respeta las decisiones explícitas de no modificar horarios publicados, liberar cupos sin esperar al estudiante y eliminar matrículas del semestre anterior, conservando cuentas.
- **Decisión de recuperación**: antes de eliminar las matrículas anteriores se crea una copia protegida, conservada por siete días desde la transición y después eliminada mediante un proceso programado. La restauración debe ser controlada para no volver a exponer datos cuya eliminación corresponda.
- **Alternativas**: limpiar solo cuando el estudiante vuelva no cumple el requisito; conservar indefinidamente el historial de matrículas del semestre anterior contradice la decisión confirmada.

## Notas de alcance

WhatsApp no está aprobado ni se incluye como integración. El hospedaje, el número final de concurrentes y la operación de recuperación ante desastres deben revisarse antes de la salida real. La constitución permanece pendiente de ratificación.
