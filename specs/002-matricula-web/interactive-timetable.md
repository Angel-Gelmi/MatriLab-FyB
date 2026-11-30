# Oferta como horario interactivo

Decisión confirmada: cada bloque importado es una opción independiente. Pulsarlo reserva una vacante usando el carrito existente y su plazo compartido de tres horas. Se conserva una sola selección por curso, control de cruces, 15 cupos, fechas y confirmación explícita. Un bloque de tres horas es una sola opción, no tres.

La oferta se presenta por laboratorio/aula/modalidad, columnas de días y eje horario con duración proporcional. Los bloques incluyen código, curso, docente, intervalo y vacantes. Se resaltan selecciones propias; llenos no se ofrecen como disponibles. La inscripción cerrada permite consultar sin reservar. Los errores de concurrencia conservan las alternativas actuales. El carrito y el horario personal permanecen reales.

El Excel genera borradores con origen: se ignoran encabezados reconocidos y se utiliza la extensión de las celdas combinadas. PLAZA es una referencia de docente pendiente, no parte del nombre del curso. Los datos ambiguos siguen requiriendo revisión; no se publica automáticamente ni se presenta el ejemplo de otra carrera como oferta real. No se modifica la base existente ni se agrupan automáticamente bloques del mismo curso.

- [X] HT-01 Mejorar lectura de encabezados y bloques combinados; pruebas con el formato de referencia.
- [X] HT-02 Preparar cuadrícula y tarjetas que envían la reserva real, estados y alternativas.
- [X] HT-03 Validar intervalos, reserva por clic, fechas, pantallas pequeñas y documentación.


Implementacion: `services/timetable.py`, `student_timetable.html` y `admin/timetable.html`; importacion abre la vista Horario visual. Los solapamientos se distribuyen en columnas separadas. Administracion conserva la tabla para corregir datos incompletos y eliminar borradores. Se retira la accion visible de unir bloques para las nuevas elecciones independientes; no se alteran agrupaciones historicas ni matriculas.

Evidencia: suite de importacion, oferta, estudiante, cuadricula y navegador: 65 aprobadas, 1 fallo de texto de alternativas y 1 ejemplo externo omitido. Corregido el texto, la prueba afectada paso. Tras incorporar la vista administrativa: 30 pruebas aprobadas y 1 prueba adicional de esa vista aprobada. Edge comprobo clic, reserva, confirmacion, ambos temas y 320/768/1280 px; se reviso la captura estudiantil. Compilacion Python y sintaxis JS correctas. Lectura real sin importar a la base: 158 bloques del archivo de referencia, sin encabezados como cursos; IS-544 del lunes reconocido de 08:00 a 11:00, Laboratorio 01, H-212, CELIA MARTINEZ. El archivo es de otra carrera y sigue siendo referencia.

La base local no fue reemplazada ni publicada. Para aplicar la nueva lectura a borradores antiguos se debe volver a importar el Excel y revisar los duplicados o retirar los borradores anteriores.
