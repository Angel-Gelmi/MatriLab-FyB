# Secuencia de importación — 29 de noviembre de 2026

Los pasos Seleccionar Excel, Revisar borradores, Validar oferta y Publicar son
enlaces disponibles en importación, revisión y validación. El paso activo se
identifica visualmente y mediante aria-current. La validación lleva a una pantalla
de confirmación; solo el POST protegido publica, revalidando dentro de la transacción.

Una oferta publicada muestra su estado y enlaces a los horarios publicados y a
las fechas de inscripción. No habilita nuevas importaciones en el mismo semestre.
No se modificaron los horarios reales durante la verificación.

Prueba integrada: XLSX generado con openpyxl, carga real por multipart, lectura,
borradores en SQLite temporal, validación, confirmación y publicación. Se comprueba
que las páginas de consulta no publiquen y que la oferta publicada no vuelva a
ofrecer el formulario de publicación. Prueba aprobada en 2,40 s; las 30 pruebas
previas de oferta e importación también pasaron.
