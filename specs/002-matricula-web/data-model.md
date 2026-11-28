# Modelo de datos propuesto

Identificadores internos estables; claves externas activadas. Las restricciones se aplican en servidor y base cuando corresponda. Los nombres son conceptuales y se adaptarán a migraciones compatibles.

| Entidad | Campos y reglas | Relaciones |
|---|---|---|
| Usuario | id, código único como texto, hash de contraseña, rol `admin`/`student`, activo | Un estudiante tiene perfil; una cuenta conserva su contraseña entre semestres. |
| Estudiante | usuario, apellidos, nombres, celular; código universitario conservado como texto | Un usuario, muchas reservas y matrículas. Celular no se exporta en reporte de matrícula. |
| Período | id, etiqueta única, inicio/fin de matrícula, inicio/fin de rectificación, estado | Una oferta y sus selecciones; fechas en UTC, entrada y vista en Lima. |
| Oferta | id, período, estado `borrador`/`publicada`, fecha de publicación | Una por período activo; la publicación congela los horarios de la oferta. |
| Curso | id, código normalizado, nombre, serie 100/200/300/400/500 | Una opción pertenece a un curso. Códigos ambiguos en importación requieren revisión. |
| Laboratorio | id, nombre, aula, aforo opcional | Muchos bloques presenciales; si se define aforo, el cupo no puede excederlo. |
| Docente | id y nombre, opcional en bloque | Docente pendiente no constituye un docente común que genere cruces falsos. |
| Opción/grupo | id, oferta, curso, grupo, cupo entero positivo, modalidad | Uno o más bloques; una plaza por estudiante en la opción conjunta. Identidad interna no es solo texto `G5`. |
| Bloque | opción, día 1–7, inicio y fin locales, laboratorio/aula o modalidad virtual, docente opcional | Todos los bloques de una opción conjunta se incluyen en comprobación y horario. `inicio < fin`; un bloque no cruza otro de la misma opción. |
| Importación | id, tipo `horarios`/`estudiantes`, estado, fecha, resumen de errores | Referencias a borradores o resultados por fila; no guardar contraseña en texto ni publicar al cargar. |
| Borrador importado | importación, hoja, celda o rango, texto original, campos interpretados, incidencias y revisión | Administración corrige, agrupa o descarta; duplicados potenciales se revisan antes de publicar. |
| Carrito | estudiante, período, inicio, vencimiento efectivo, estado | Un carrito abierto por estudiante/período; inicia con primer agregado y termina al confirmar, vaciarse o vencer. |
| Selección | estudiante, opción, carrito si corresponde, estado y fechas | Estados `reservada`, `confirmada`, `retirada`, `vencida`, `rectificada`; mantiene relación con selección previa durante el mismo semestre. |

## Invariantes

1. Cada estudiante tiene como máximo una selección vigente por curso y período, considerando reservas aún no vencidas y matrículas confirmadas.
2. Por opción, confirmadas más reservas vigentes no superan el cupo; confirmar una reserva vigente no requiere una plaza adicional. El vencimiento comunicado es el mínimo entre inicio + 3 horas y cierre original; el efectivo es el mínimo entre el comunicado y el cierre vigente. En el límite ya no es vigente y no se reactivan reservas al ampliar fechas.
3. No se solapan bloques del horario del estudiante; bloques contiguos son válidos. Comparar todos los bloques de cada opción.
4. No se cambia ni añade un horario en una oferta publicada. Las opciones de otro semestre se preparan separadamente antes de la transición.
5. El cambio de opción preserva origen si no se confirma destino; la reserva y el cambio son transacciones indivisibles.
6. En rectificación se confirma cada acción individualmente; puede matricularse por primera vez alguien que perdió el cierre.
7. Al preparar nuevo semestre se eliminan matrículas anteriores, se sustituyen horarios y se conservan cuentas y hashes. Se mantiene una copia protegida siete días para recuperación y después se elimina; la recuperación se prueba con datos ficticios.

## Transiciones

- Oferta: `borrador → publicada`; no hay edición o incorporación de horarios después de publicar.
- Carrito: `abierto → confirmado / vencido / cancelado`; si queda vacío se cierra y una futura selección inicia un plazo nuevo.
- Selección: `reservada → confirmada / retirada / vencida`; `confirmada → retirada / rectificada` solo en rectificación. La nueva selección de un cambio se confirma en la misma transacción que cierra la anterior.
- Importación: `recibida → revisable / error`; los cambios a la oferta ocurren únicamente en la etapa de preparación y tras revisión.
