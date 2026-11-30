# Rediseño funcional autorizado del frontend

## Specify y Clarify

Fuente: solicitud de rediseño integral adjunta por el propietario. Complementa `spec.md` y `change-offer-all-courses.md`; no recupera requisitos superados de `001-matricula-laboratorios`.

Se conservan Flask/Jinja, SQLite, permisos, CSRF, reservas de tres horas, confirmación explícita, rectificación atómica, grupos de 15, ausencia de filtro por serie y horas del Excel no editables. No hay PDF, WhatsApp, estados de usuario inventados, selección masiva ni porcentajes de progreso de carga simulados. El horario personal imprimible es una vista del navegador, no un certificado institucional.

### Requisitos y aceptación

- UI-01: navegación por módulos reales: resumen, oferta, importación, laboratorios, períodos, matrículas/reportes y usuarios. Cada enlace abre una vista separada y conserva autorización administrativa; no hay módulos vacíos.
- UI-02: resumen calculado desde registros del semestre vigente, distingue estudiantes únicos, matrículas, reservas, cupos publicados y borradores. Cero se muestra como cero; bloques conjuntos no duplican cupos del resumen.
- UI-03: oferta con búsqueda, filtros de laboratorio/día/modalidad/estado, orden y páginas; agenda semanal alternativa con detalle. Los filtros se aplican a todos los bloques. El semestre es el vigente, pues los anteriores se eliminan por regla aprobada.
- UI-04: carga XLSX con selección/arrastre, nombre/tamaño, indicador indeterminado mientras se envía y pasos reales hasta revisión. No publicación automática. Vista previa de publicación comparte validaciones con el POST y el POST vuelve a validar.
- UI-05: edición agrupada por información académica, ubicación y horario de solo lectura; origen desplegable; aviso de cambios sin guardar y cancelación.
- UI-06: portal estudiantil con búsqueda, ocupación real, selección y horario personal. Llenos no se ofrecen, cruces y alternativas se conservan; impresión del horario confirmado sin datos de otros usuarios.
- UI-07: tokens de color claro/oscuro con preferencia local persistente, menú plegable, teclado, foco, etiquetas y mensajes. Sin datos personales en almacenamiento local.
- UI-08: comprobar recorridos funcionales, datos de indicadores y autorización en pruebas aisladas; navegador a 320/768/1280 px en ambos temas, sin desborde de página.

## Plan y análisis de coherencia

La página administrativa actual mezcla carga, fechas y usuarios y renderiza más de 200 opciones. Se dividirá en parciales Jinja manteniendo las rutas POST y sus validaciones. Consultas agregadas en `services/admin_views.py` alimentarán indicadores y listados; no modifican el modelo ni los datos. Los filtros/páginas de oferta se procesarán en servidor; búsqueda de usuarios y cursos estudiantiles progresiva en JS. Calendario como agenda de siete días, sin arrastrar horarios publicados.

El estilo elegido es `framed-sheet`, semilla 1249819678: marco verde gris institucional, superficie de trabajo clara y marca de laboratorio con tipografía del sistema (Segoe UI en Windows). La pregunta del resumen es «¿qué falta para publicar y cuántas plazas están ocupadas?»; oferta «¿qué grupo debo revisar?»; estudiante «¿qué laboratorio puedo llevar?». El elemento propio es la relación entre oferta revisada, reserva de tres horas y cupos publicados. No se añaden estadísticas históricas que no existan.

La autorización del documento permite estas nuevas vistas de consulta y navegación. Las funciones condicionales sin backend, como PDF, quedan excluidas. La vista previa es informativa: nunca sustituye las validaciones transaccionales al publicar.

## Tasks

- [X] UI-T01 Separar consultas y módulos administrativos, conservar acciones y permisos.
- [X] UI-T02 Crear layout, navegación, tokens y temas accesibles.
- [X] UI-T03 Implementar búsqueda/filtros/páginas/agenda y resumen con datos reales.
- [X] UI-T04 Mejorar carga, revisión, edición y vista previa de publicación.
- [X] UI-T05 Mejorar portal estudiantil, ocupación, búsqueda e impresión propia.
- [X] UI-T06 Ejecutar pruebas funcionales y visuales; registrar límites y resultados.

## Evidencia de implementación — 28 de noviembre de 2026

- `services/admin_views.py` centraliza las consultas y los indicadores; `templates/admin/` separa los siete módulos sin sustituir los POST existentes. `base.html`, `style.css`, `theme.js` y `ui.js` comparten navegación, controles, temas y mensajes.
- `test_offers.py` comprueba acceso administrativo, indicadores sin duplicar bloques, filtros sobre bloques adicionales, paginación, vista previa sin escritura y revalidación al publicar. La prueba de duplicados utiliza la huella del formulario HTML; la huella excluye los indicadores calculados para evitar invalidar una revisión por datos de presentación.
- Ejecución general: 95 aprobadas, 1 omitida y 1 fallo de contraste al cambiar de tema (63,64 s). Se eliminó la transición de fondo que cambiaba a distinta velocidad del texto. La única prueba fallida se repitió después de corregirlo: `tests/test_browser.py`, 1 aprobada (26,25 s). Resultado combinado: 96 pruebas aprobadas; 1 ejemplo externo opcional omitido por no configurar `MATRILAB_REFERENCE_XLSX`. Los XML están en `.test-artifacts/verification.xml` y `browser-verification.xml` (artefactos locales, excluidos de Git).
- El recorrido de Edge verifica estudiante, reserva, aviso de salida, confirmación, Administración, sus siete módulos, filtros y edición a 320/768/1280 px, ambos temas, persistencia del tema, contraste visible, ausencia de desbordamiento general y errores JavaScript. Capturas en `.test-artifacts/`.
- `compileall` de Python, comprobación de sintaxis de ambos JS y `git diff --check` sin errores. Lint visual: 0 fallos, 3 avisos sobre rótulos de contexto sobre el título; se conservan para identificar semestre, acceso y edición.
- Inspector visual del resumen a 1280/768/320 px: 0 fallos, 1 aviso de espacio en la zona de indicadores móvil. Se revisaron las capturas: corresponde a la disposición de indicadores en dos filas, no a contenido faltante. También se revisaron capturas del portal estudiantil en tableta y usuarios en tema oscuro. Evaluación interna: diseño 7/10, usabilidad 8/10, creatividad 7/10 y contenido 8/10; 7,4/10 ponderado. Es una interfaz funcional coherente, con margen para acortar formularios largos en una futura evaluación con usuarios.
- Se conserva la base local existente. Se reinició únicamente el proceso `serve.py` identificado en el puerto 5000 y `/login` respondió HTTP 200.

### Límites

La verificación automatizada no certifica accesibilidad exhaustiva ni reemplaza pruebas con personas o un teléfono físico. La impresión es la función del navegador, no una exportación PDF institucional. No se implementaron WhatsApp ni despliegue público. Las tareas previas de ratificación y evaluación humana permanecen abiertas; este rediseño no las marca como realizadas.
