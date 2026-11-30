# Limpieza del proyecto

El usuario autorizó retirar archivos innecesarios, conservando los documentos y el funcionamiento de la web. Se revisaron importaciones Python, rutas Flask, referencias de plantillas y dependencias de pruebas antes de eliminar.

## Retirado

- `matrilab/db/migrations.py` y `matrilab/db/schema.sql`: migración y esquema experimental `ml_*`, sin integración con el arranque o las operaciones actuales. La aplicación utiliza `runtime.py` y `runtime_schema.sql`, que se conservan.
- `tests/test_migrations.py` y `tests/test_models.py`: once pruebas exclusivas de ese esquema experimental. Se mantienen las pruebas de migración real, conservación de cuentas, concurrencia, copias y recuperación.
- `templates/student_import_result.html`: vista antigua sin referencias desde rutas ni otras plantillas. La revisión actual utiliza `import_review.html`.
- `.test-artifacts/integrate_oop.py`: script de transformación de una sola ejecución, ya aplicado; no sirve para iniciar ni mantener el sistema actual.
- `.test-artifacts/admin-preview.html`: copia temporal generada por la prueba de navegador; puede regenerarse al ejecutar esa prueba.

## Conservado

Todos los documentos existentes, incluyendo versiones anteriores, README, `documentos/` y `specs/`, se conservaron sin cambios. Las referencias históricas de esos documentos al esquema experimental describen una etapa anterior; este informe registra su retirada sin reescribir la historia.

Se conservan `instance/` con sus datos, secretos y copias; `.git/`; `.agents/` y `.specify/` como herramientas de Spec Kit; `.taste-skill/` como contexto del diseño; scripts de generación de documentos, reportes de pruebas y herramientas de inicio. Las clases del temario y la utilidad de agenda JSON/pickle siguen siendo parte del alcance aprobado, aunque algunas se utilicen desde consola.

La revisión automática de seguridad rechazó el borrado masivo de capturas temporales sin proporcionar una razón más específica. No se intentó eludir el bloqueo; se conservaron las capturas y cachés. Estas últimas pueden regenerarse automáticamente al ejecutar Python y pytest.

## Verificación

- Análisis de importaciones: ningún módulo local faltante.
- Comparación SHA-256: 40 archivos protegidos de documentos, especificaciones e instance sin cambios ni pérdidas.
- Login del servidor local: HTTP 200.
- Regresión completa: `python -m pytest -q --disable-warnings --maxfail=1`: **130 aprobadas, 1 omitida en 93.15 segundos**. La omisión requiere el Excel externo opcional. Incluye pruebas de navegador, matrícula, importación y concurrencia. El recorrido de navegador vuelve a generar capturas y `admin-preview.html`, que permanecen como artefactos temporales.

No se cambió la interfaz ni el esquema de la base de datos. La reducción del número de pruebas corresponde a las once pruebas del experimento retirado, no a la eliminación de cobertura de los flujos actuales.
