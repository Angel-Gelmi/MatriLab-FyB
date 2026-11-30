# Revisión de textos — 2026-11-29

Solicitud: revisar la escritura de la interfaz y corregir caracteres dañados.

- El texto «Administraci?n» procedía del nombre almacenado de la cuenta administrativa, no de la codificación de la plantilla. Se corrigió únicamente ese nombre a «Administración», con copia protegida previa y coincidencia exacta. No se cambiaron credenciales, cursos, horarios ni matrículas.
- Revisados textos visibles de las plantillas, mensajes JavaScript y fuentes Python. UTF-8 conservado; retirada la marca BOM de la plantilla de ingreso.
- Corregida concordancia en cantidades: grupo encontrado/publicado, borrador, horario, estudiante, vacante, observación, pendiente y resultado. Resúmenes con etiquetas claras para evitar plurales incorrectos.
- «Guardar horario» identifica la acción del formulario de revisión. Mejorada la explicación de horarios que no pueden representarse por datos incompletos.
- Pruebas de oferta, mejoras administrativas y navegador: 36 aprobadas. Navegador a 320, 768 y 1280 píxeles. Tras los ajustes adicionales de concordancia, comprobadas ocho pantallas administrativas y la pantalla estudiantil con una copia temporal de los datos actuales: HTTP 200 y sin caracteres dañados en el texto visible.
- `git diff --check` sin errores. Servidor local reiniciado para cargar las plantillas actualizadas.

No se infirieron correcciones de nombres propios ni de los títulos de cursos importados: estos requieren contrastarlos con su fuente académica.
