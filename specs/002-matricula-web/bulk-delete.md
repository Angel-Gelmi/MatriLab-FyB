# Eliminación de borradores seleccionados

Solicitud del propietario: seleccionar horarios o todos para eliminarlos desde la tabla de oferta.

Se permite seleccionar filas de la página actual o solicitar todos los borradores del semestre vigente, incluso los ocultos por filtros o paginación. Antes de eliminar, una pantalla muestra el alcance y requiere confirmación. Los identificadores quedan fijados en esa revisión; nuevos borradores posteriores no se incluyen automáticamente.

Solo Administración, con CSRF válido. La oferta publicada sigue protegida. La eliminación verifica nuevamente semestre, publicación y ausencia de matrículas/reservas dentro de una transacción; si algún registro no es válido, no elimina ninguno. Incluye bloques asociados y revisiones de duplicados. No cambia usuarios ni fechas.

- [X] BD-01 Añadir selección por fila/página y acción para todos los borradores.
- [X] BD-02 Confirmación y eliminación atómica con controles de permisos y estado.
- [X] BD-03 Probar selección, todos, revisión sin escritura, cambios concurrentes y permisos.

Evidencia: `python -m pytest tests/test_offers.py tests/test_browser.py -q`: 23 aprobadas en 27,89 s. Se verifica revisión sin borrar, eliminación de bloques, conservación de borradores añadidos después de revisar, rechazo atómico ante publicación/cambio de semestre/registro desaparecido/matrícula, CSRF y rol. El recorrido de navegador comprueba la tabla actualizada a 320/768/1280 px en ambos temas. Sintaxis Python/JavaScript y `git diff --check` sin errores. No se eliminan registros de la base real durante la implementación.
