# Tareas

- [x] T001 Configurar dependencias y persistencia en requirements.txt y app.py
- [x] T002 Implementar acceso, roles y protección de formularios en app.py
- [x] T003 [US1] Implementar carrito transaccional y vencimiento en app.py
- [x] T004 [US1] Implementar selección, confirmación y horario en templates/
- [x] T005 [US2] Implementar extracción y borradores Excel en importer.py y app.py
- [x] T006 [US2] Implementar administración de oferta y períodos en templates/
- [x] T007 [US3] Implementar rectificación y alternativas en app.py y templates/
- [ ] T008 Implementar pruebas de integración en tests/
- [x] T009 Documentar instalación y límites en README.md

- [ ] T010 Completar verificaci?n visual en navegador y pruebas adicionales de seguridad y carga.
- [ ] T011 Implementar aviso al salir con reservas pendientes y evaluar integraci?n de WhatsApp.

## Tareas de trazabilidad y verificación adicionales

Las marcas anteriores reflejan el estado previo y no sustituyen evidencia. Las
siguientes tareas concretan las reglas confirmadas sin alterar los identificadores
existentes. Las dependencias se indican en cada línea.

- [ ] T012 Revisar `.specify/memory/constitution.md` y ratificar sus principios con el propietario. Dependencias: ninguna. Cierre: fecha de ratificación documentada.
- [ ] T013 Verificar importación de `Horario_laboratorios.xlsx` en `importer.py` y `tests/`: cinco hojas, celdas combinadas, modalidad virtual y trazabilidad. Dependencias: T005. Cierre: resultados reales y casos ambiguos documentados sin publicación automática (CA-001, CA-008).
- [ ] T014 Verificar oferta y cupos de distintas series en `app.py` y `tests/`. Dependencias: T003–T006. Cierre: CA-002, CA-005 y alternativas compatibles CA-006 demostradas.
- [ ] T015 Probar en `tests/` reserva persistente, tres horas desde primer grupo y cierre temprano. Dependencias: T003. Cierre: CA-003 y CA-004, incluidos límites exactos y reinicio.
- [ ] T016 Probar rectificación transaccional en `tests/`, incluyendo última vacante y fallo. Dependencias: T007. Cierre: CA-007 y restricciones de período.
- [ ] T017 Verificar separación de roles, CSRF, contraseñas y exposición de datos en `app.py` y `tests/`. Dependencias: T002. Cierre: CA-009 con pruebas de acceso directo.
- [ ] T018 Completar aviso de salida y plazo pendiente en `templates/` y probarlo en navegador. Dependencias: T003, T011. Cierre: el aviso no libera reservas por abandonar la página.
- [ ] T019 Ejecutar recorridos completos en móvil y escritorio y registrar resultados en `specs/001-matricula-laboratorios/validation.md`. Dependencias: T013–T018. Cierre: evidencia por criterio, defectos y estado real documentados.
- [ ] T020 Revisar seguridad, despliegue y respaldo en `README.md`; documentar límites de SQLite y configuración. Dependencias: T017 y T019. Cierre: guía reproducible y pendientes de producción explícitos.
- [ ] T021 Resolver con el propietario si se requiere agrupar bloques y cualquier integración WhatsApp antes de ampliar el alcance. Dependencias: ninguna. Cierre: decisión documentada; no se implementa integración no aprobada.
