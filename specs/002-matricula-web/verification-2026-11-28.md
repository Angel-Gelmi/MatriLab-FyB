# Verificación de continuación — 2026-11-28

Este registro actualiza las limitaciones históricas de `implementation-notes.md`. Se trabajó sobre bases temporales, sin eliminar ni migrar datos reales. No se reinició la planificación.

## Resultados ejecutados

- Suite completa anterior a los últimos ajustes: `python -m pytest -q`: **86 aprobadas**, 62,50 s. Incluye recorrido real en Edge, reserva, aviso de salida, confirmación, Administración y vistas a 320 y 1280 px. Capturas locales en `.test-artifacts/` (excluidas de Git).
- Después de reforzar migración, recuperación y competencia por cambio de grupo: `python -m pytest -q tests/test_runtime_migration.py tests/test_periods.py tests/test_concurrency.py`: **11 aprobadas**, 8,82 s.
- Después de eliminar la dependencia obligatoria de Downloads: `python -m pytest -q tests/test_app.py::test_lectura_excel_real tests/test_schedule_import.py tests/test_excel_security.py`: **6 aprobadas, 1 omitida**, 2,16 s. La omitida es el ejemplo externo optativo, habilitado por `MATRILAB_REFERENCE_XLSX`; las muestras sintéticas son portables.
- No se suman estas ejecuciones como si fueran pruebas distintas ni se afirma una nueva ejecución completa de la suite después de los últimos ajustes.

## Trazabilidad y ubicaciones reales

Los archivos previstos en Tasks se han reutilizado según la regla del plan que permite conservar `app.py` e `importer.py`. Marcar una función terminada no implica haber extraído todas las rutas al módulo previsto. T020 y T032 conservan pendiente esa extracción explícita.

| Requisitos / tareas | Implementación | Evidencia |
|---|---|---|
| FR-001, 001a–f, 020; T013,016,021–024,076,082,083 | `app.py`, `matrilab/config.py`, `imports/students.py` | `test_app.py`, `test_config.py`, `test_student_import.py`: roles, titularidad, CSRF, límites, hashes, identidad presencial, revocación y preservación de contraseñas |
| FR-002,002a,025; T012,015,018,025–027,070,071,084,085 | `db/runtime.py`, `services/periods.py`, `services/backups.py` | `test_runtime_migration.py`, `test_periods.py`: conservación, copia protegida, rollback, siete días, recuperación aislada y rechazo de datos ambiguos |
| FR-003–007,022; T030,031,033–039,077,078,087–089 | `importer.py`, `app.py`, `services/offers.py`, plantillas de revisión | `test_schedule_import.py`, `test_offers.py`: celdas combinadas, datos incompletos, hoja no reconocida, origen, duplicados revisables, aforo, agrupación explícita y publicación completa inmutable |
| FR-008–011,019; T040–048,086,090 | `app.py`, `templates/student.html` | `test_app.py`, `test_offers.py`, `test_concurrency.py`: cinco series, consultas sin reserva, todos los bloques, alternativas y 50 estudiantes compitiendo por diez plazas |
| FR-012–016; T049–055,079–081,093 | `app.py`, `services/expiration.py`, `maintenance.py`, `static/reservation.js` | `test_app.py`, `test_expiration.py`, `test_maintenance.py`, `test_browser.py`: persistencia entre sesiones, cierre original y adelantado, última plaza propia, rollback, limpieza sin HTTP, reinicio y aviso de salida |
| FR-017–018; T056–060,091 | `app.py`, `templates/confirm_action.html` | `test_app.py`, `test_concurrency.py`: confirmación individual, ventana cerrada, cambio fallido y dos estudiantes intentando cambiar a la última plaza; el perdedor conserva su origen |
| FR-023,024; T028,029,072,073,092,094 | `imports/validation.py`, `services/reports.py` | `test_student_import.py`, `test_excel_security.py`, `test_reports.py`: límites ZIP/XML antes de abrir, archivo malformado, fórmulas rechazadas, reporte ordenado solo con confirmados y sin celulares |
| FR-021,021a; T061,064,095 parcialmente | `static/style.css`, `templates/base.html` | `test_browser.py`: Edge, teclado inicial/foco, contraste del texto visible y ausencia de desborde a 320/1280; aún no equivale a auditoría exhaustiva ni prueba en teléfono físico |
| T014,062,065–067,097 | `db/seed.py`, `serve.py`, `scripts/install-startup.ps1`, `README.md` | `test_seed.py`, pruebas sintéticas; sintaxis Python y PowerShell comprobada; tarea de inicio de Windows preparada pero no instalada |

## Decisiones técnicas cerradas

- La web usa el esquema incremental `runtime_schema.sql`. El esquema alternativo `schema.sql` sigue experimental; sus restricciones no se presentan como garantías del esquema real.
- La migración preserva datos compatibles y crea copia antes de cambios. Rechaza duplicidad normalizada de curso, sobrecupo, oferta no publicada con matrículas y reservas sin carrito propio abierto, sin decidir qué estudiante perdería su plaza.
- El cambio de semestre y la recuperación activan borrado seguro de SQLite. La recuperación se realiza en una carpeta nueva, conserva cuentas y hashes, elimina datos académicos y compacta la base recuperada. No se presenta como eliminación forense de copias externas del disco.
- El mantenimiento corre cada 30 segundos mientras el servidor está en ejecución y al arrancar. El servidor valida vencimientos al operar aunque la limpieza se retrase. Un equipo apagado no ejecuta tareas; al volver a arrancar se procesan los vencimientos y la retención pendiente.

## Pendientes que no se deben dar por cumplidos

- T020 y T032: extracción de las rutas de autenticación y del lector de horarios a los módulos previstos; la funcionalidad ya existe y está probada en sus archivos actuales.
- T061,064,095: revisión completa de etiquetas/errores, todos los recorridos con teclado y teléfono físico, además de la evidencia automática disponible.
- T069,074,075,096: ratificación de constitución/lista de calidad y prueba de usabilidad con cinco personas; no se inventaron resultados de participantes.
- T068: revisión final de archivos destinados al commit y publicación de estos cambios. El remoto existente es `Angel-Gelmi/MatriLab-FyB`, rama `main`; esta continuación no hizo push.
- Despliegue externo, HTTPS y configuración efectiva del inicio automático de Windows no se han ejecutado. WhatsApp continúa fuera del alcance aprobado.
