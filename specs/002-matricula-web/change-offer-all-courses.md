# Cambio confirmado por el usuario: oferta completa y cupo 15

Esta decisión posterior sustituye el filtro obligatorio por series de FR-008 y SC-001 y el cupo configurable de FR-005/006. El resto de las reglas de reservas, matrícula, publicación y rectificación se mantiene.

- El estudiante ve todas las opciones publicadas con vacantes, sin seleccionar serie. Las opciones llenas siguen ocultas; consultar no reserva.
- La revisión no solicita serie. Los valores históricos pueden conservarse internamente, pero no limitan la oferta ni bloquean la publicación.
- El cupo es 15 por grupo/opción para todos los cursos. La importación, creación, edición y publicación aplican ese valor en servidor, sin aceptar un cupo alterado en el formulario. El aforo físico definido sigue siendo un límite de publicación.
- Inicio y fin no se solicitan manualmente: se conservan del Excel y se muestran como información. Un archivo sin horas válidas debe corregirse antes de publicar; no se inventan horarios ni se desactiva la detección de cruces.
- Curso, código, grupo, docente opcional, laboratorio, aula, día y modalidad mantienen la revisión existente. Las clases virtuales siguen identificadas.

## Criterios de aceptación y tareas

- [X] Mostrar cursos de distintas series juntos, incluso con una URL antigua `?serie=...`; una consulta no crea reservas. Evidencia: prueba parametrizada de `tests/test_app.py`.
- [X] Quitar controles de serie, inicio, fin y cupo editable; ignorar valores manipulados y conservar las horas originales. Evidencia: `test_revision_sin_serie_ni_horas_manuales_conserva_excel`.
- [X] Publicar sin serie, fijar cupos a 15 y rechazar horarios sin horas. Evidencia: pruebas de `tests/test_offers.py`.
- [X] Actualizar los 206 grupos del semestre local a 15, dentro de una transacción precedida por copia protegida y comprobación de ocupación/aforo. No se eliminaron selecciones ni cuentas.

La revisión actual de datos y las vistas se modificaron en `app.py`, `templates/edit.html` y `templates/student.html`. Esta solicitud autoriza la actualización puntual del cupo existente; no habilita edición general de horarios publicados.
