# Mejoras administrativas aprobadas — 2026-11-29

Estas decisiones posteriores prevalecen sobre restricciones anteriores de horas de solo lectura y reportes sin celulares.

- Una importación de horarios prepara una revisión; solo una confirmación reemplaza los borradores del semestre. La oferta publicada permanece bloqueada. Una revisión desactualizada no puede sobrescribir cambios posteriores.
- Mostrar primero los borradores con problemas, explicar cada problema y ofrecer acceso a corregir; permitir ver todos.
- Editar inicio y fin en borrador, conservando el origen del Excel y rechazando cruces de aula/docente al guardar.
- Antes de publicar, mostrar cursos, horarios, ambientes, modalidades, cupos y fechas; bloquear si hay problemas y enlazar sus correcciones. Publicación con confirmación explícita.
- Tras publicar, ofrecer Programar inscripción. Fechas en Lima, intervalos completos y rectificación posterior a matrícula, sin superposición. Consulta estudiantil disponible antes de abrir.
- Importar estudiantes con revisión de altas y cambios de apellidos, nombres y celular. Conservar contraseñas y matrículas existentes. Nunca convertir cuentas administrativas.
- Exportar solo matrículas confirmadas: Resumen y Lista completa, ordenada por curso, día, hora y estudiante; incluir apellidos, nombres, código y celular como texto.
- Exigir aforo confirmado de al menos 15 por laboratorio/aula presencial; reutilizar confirmación. Virtuales exentos.

## Plan y tareas verificables

Conservar Flask/Jinja/SQLite/openpyxl. Las revisiones se guardan en servidor, ligadas al administrador y semestre, con caducidad y huella del estado revisado. Confirmación transaccional con BEGIN IMMEDIATE; datos personales fuera de cookies. Pruebas en bases temporales.

- [X] ADM-01 Revisiones persistentes de horarios y estudiantes, confirmación, cancelación, caducidad y protección frente a cambios concurrentes.
- [X] ADM-02 Corrección de horas, prioridad de problemas, aforo y resumen de publicación.
- [X] ADM-03 Programación sin solapamiento y siguiente paso tras publicación.
- [X] ADM-04 Reporte con resumen y detalle ordenado, celular y protección de texto Excel.
- [X] ADM-05 Pruebas de regresión y evidencia real; preservar datos de producción.

## Evidencia — 2026-11-29

- `python -m pytest -q --disable-warnings --ignore=tests/test_browser.py`: **115 aprobadas, 1 omitida**, 82,29 s. Incluye las seis primeras pruebas de `test_admin_improvements.py`, además de reservas, concurrencia, importación y reportes. La omisión existente no se cuenta como conformidad.
- Tras añadir pruebas de prioridad de problemas, limpieza y migración v1→v2, y ajustar la tabla móvil: `python -m pytest tests/test_admin_improvements.py tests/test_browser.py -q --disable-warnings`: **9 aprobadas**, 40,01 s.
- Navegador Edge real en modo automatizado: 320, 768 y 1280 px, temas claro/oscuro, sin errores JavaScript ni desbordamiento global. Nuevas pantallas de revisión de importación, publicación y horas editables. Capturas locales en `.test-artifacts/`; inspección visual de publicación escritorio e importación móvil. Las tablas anchas usan desplazamiento horizontal indicado al usuario.
- Migración incremental 2: tabla privada `import_reviews`, copia protegida antes de actualizar una base v1; pruebas de idempotencia y preservación. Caducidad de revisiones procesada por el mantenimiento existente y limpieza en transición de semestre.
- Reinicio de `serve.py`: `/login` responde HTTP 200. Base real: 2 usuarios, 27 horarios y 13 selecciones antes y después; integridad SQLite correcta. No se importó, publicó ni reemplazó oferta real para estas pruebas.
- `git diff --check` sin errores de espacios. No se hizo commit ni push; se conservan los cambios anteriores del proyecto.

Las casillas de revisión humana de la constitución/especificación y la validación con un Excel real de Farmacia y Bioquímica siguen siendo independientes de estas pruebas. No se ha desplegado un sitio público ni activado WhatsApp.
