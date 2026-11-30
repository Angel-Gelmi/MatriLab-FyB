# Análisis de coherencia — MatriLab-FyB

> Documento histórico. El trabajo vigente está en [002-matricula-web](../002-matricula-web/spec.md), incluida la [oferta sin series](../002-matricula-web/change-offer-all-courses.md) y el [rediseño de interfaz](../002-matricula-web/frontend-redesign.md).

Fecha: 2026-11-27. Alcance: constitución propuesta, especificación, plan y tareas.
Este análisis documental no certifica la aplicación ni reemplaza las pruebas.

## Matriz de trazabilidad

| Requisito | Evidencia o criterio solicitado | Tareas |
|---|---|---|
| FR-001 acceso y roles | CA-009: autenticación, separación y acceso directo | T002, T017 |
| FR-002 Excel | CA-001: hojas, origen, celdas combinadas y borrador | T005, T013 |
| FR-003 oferta | CA-008: revisión de datos, cupos y modalidad | T006, T013 |
| FR-004 disponibilidad | CA-002 y CA-005: series y plazas | T004, T014 |
| FR-005 reserva | CA-003 y CA-004: tres horas, persistencia y cierre | T003, T015 |
| FR-006 integridad | CA-005 y CA-006: concurrencia y cruces | T003, T014–T015 |
| FR-007 confirmación | CA-004 y horario personal | T004, T015, T019 |
| FR-008 rectificación | CA-007: transacción y período | T007, T016 |
| FR-009 alternativas | CA-006: mismo curso, vacante y sin cruce | T007, T014 |
| FR-010 virtual/docente | CA-008: modalidad y docente pendiente | T005–T006, T013 |
| FR-011 avisos | Aviso al entrar y al salir; WhatsApp sin decisión | T011, T018, T021 |

## Hallazgos y límites

- La constitución es propuesta: requiere ratificación, registrada en T012.
- Los criterios de éxito de la especificación y los escenarios anteriores deben
  ejecutarse y documentarse; las casillas antiguas no demuestran conformidad.
- La agrupación de bloques y una eventual integración WhatsApp requieren definición
  adicional antes de ampliar su comportamiento (T021).
- El Excel de muestra es de otra carrera; su lectura no garantiza compatibilidad
  con documentos reales de Farmacia y Bioquímica (T013).
- Las fechas se interpretan en hora de Lima; los límites exactos y la persistencia
  de reservas tras reinicio requieren evidencia específica (T015).
- El despliegue, seguridad, concurrencia y accesibilidad necesitan comprobación
  integral antes de usar datos reales (T017, T019–T020).

La revisión no ha ejecutado suites ni validado todos los puntos de la implementación
en esta actualización documental. `validation.md` debe recoger resultados reales.
