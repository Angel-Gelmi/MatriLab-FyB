# Formato de listado de estudiantes — 2026-11-29

Solicitud aprobada: admitir el listado mostrado con encabezados Código, Nombre Completo, Correo y Teléfono, precedidos por títulos y una columna de numeración.

Se detectan encabezados en las primeras 100 filas, independientemente de su columna, sin depender de mayúsculas ni tildes. Se ignoran columnas auxiliares y hojas sin encabezados reconocibles; las filas incorrectas se explican con hoja y fila. Se conserva la plantilla anterior. Códigos y teléfonos se leen como texto, incluidas máscaras numéricas con ceros iniciales. Fórmulas no admitidas en los campos importados.

Nombre completo con coma: apellidos antes de la coma y nombres después. Sin coma: separación sugerida de las dos primeras palabras, explícitamente señalada y editable en la revisión. Conservar el nombre original y correo en `student_contacts`; no enviar mensajes ni habilitar integraciones de correo. La migración incremental v3 preserva perfiles, contraseñas y matrículas.

La carga sigue siendo una revisión. Solo al confirmar se crean cuentas, con código como usuario y contraseña inicial almacenada con hash. Las cuentas existentes conservan su contraseña. Los errores de formato se comunican concretamente, sin ocultarlos bajo un mensaje genérico.

Pruebas: libro sintético con títulos combinados, encabezados B10:F10, columna auxiliar G, hoja informativa, nombres con/sin coma, correo, teléfonos y códigos con ceros; revisión, confirmación y persistencia real en base temporal.

## Verificación realizada

- Archivo real `C:/Users/HP/Downloads/Listado de alumnos.xlsx`: 54 estudiantes reconocidos, 54 correos, sin errores de lectura; 32 separaciones de nombre sugeridas que requieren revisión humana.
- Recorrido HTTP con el archivo real en base temporal: carga, vista previa sin crear usuarios, confirmación y creación de 54 cuentas con sus contactos. No se importaron cuentas en producción ni se modificó el Excel.
- 22 pruebas de importación, migración, reportes y mejoras administrativas aprobadas.
- Regresión de importación, acceso, administración y navegador: 51 aprobadas, 1 omitida; 80,96 segundos. Incluye pantallas a 320, 768 y 1280 píxeles.
- Servidor reiniciado; `/login` HTTP 200, esquema v3, integridad SQLite correcta. Base actual conserva 2 usuarios, 27 horarios y 13 selecciones.
