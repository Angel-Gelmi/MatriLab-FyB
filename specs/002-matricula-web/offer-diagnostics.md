# Diagnóstico por horario

Petición: indicar junto a cada borrador qué falta para completarlo y publicarlo.

La columna Estado muestra todos los errores del horario, identificando sus bloques y la acción necesaria. La edición repite el diagnóstico. El filtro de pendientes y el resumen usan el mismo resultado que la validación transaccional de publicación. Se contemplan código, curso, grupo, día, modalidad, ubicación presencial, horas, aforo, cruces, nombres contradictorios y duplicados no revisados. Docente pendiente y ubicación virtual no bloquean por sí solos. Las horas se corrigen en el Excel; no se inventan ni se habilita su edición manual.

- [X] DG-01 Compartir diagnóstico completo entre listado, edición y publicación.
- [X] DG-02 Mostrar acciones y referencias de bloques/horarios afectados.
- [X] DG-03 Probar errores múltiples, requisitos por modalidad y consistencia con publicación.


Evidencia: 59 pruebas funcionales aprobadas y 1 ejemplo externo omitido. El recorrido de navegador tuvo un fallo inicial; al ejecutar solo `tests/test_browser.py` nuevamente, paso (1 prueba, 25,64 s). Resultado combinado: 60 aprobadas, 1 omitida. Se verificaron errores multiples, coincidencia entre diagnostico y bloqueo de publicacion, bloques asociados, modalidad virtual y docente opcional. Compilacion Python y diff sin errores. Consulta de solo lectura sobre los datos locales: 43 horarios, 41 con observaciones (incluye cruces y duplicados, no solo campos vacios); no se editaron ni publicaron esos datos.


Cambio posterior solicitado: se retira Grupo de los campos de captura y de los avisos obligatorios. Se conserva la identidad importada internamente; si no existe, el sistema asigna una referencia basada en el ID al guardar o publicar. No se cambia el cupo, las horas, el curso ni los permisos. Evidencia: 25 pruebas de oferta aprobadas, incluida edicion sin campo grupo y publicacion con referencia automatica.
