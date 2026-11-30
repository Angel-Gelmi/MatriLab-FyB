# Correcciones y ampliación de oferta publicada

Solicitud aprobada el 30 de noviembre de 2026: agregar laboratorios manualmente desde la web, advertir problemas y corregir períodos y horarios después de publicar. El usuario eligió proteger horarios con reservas o matrículas activas.

## Comportamiento

- Agregar laboratorio crea un borrador del semestre actual, incluso con oferta publicada.
- Editar exige que no existan selecciones reserved o confirmed, tanto al abrir como dentro de la transacción de guardado. No se cambia de semestre desde este formulario.
- Guardar una corrección retira únicamente ese horario de la oferta pública hasta su revisión y nueva publicación. Los otros horarios y matrículas se conservan.
- Las coincidencias de aula o docente y cruces entre bloques impiden guardar; los demás pendientes se muestran y bloquean publicar hasta resolverlos.
- La publicación vuelve a validar la oferta completa y publica sus borradores de forma atómica. Conserva el registro del semestre mediante actualización, sin duplicarlo.
- Períodos permite corregir fechas después de publicar, conserva validación de ventanas y vencimiento de reservas. Incluye accesos a corregir y publicar horarios.
- La sustitución masiva por Excel sigue bloqueada después de publicar para proteger la oferta existente. La ampliación solicitada se realiza mediante Agregar laboratorio.

## Verificación

Pruebas en tests/test_offer_revisions.py: corrección y republicación, protección de reservas y matrículas incluso si aparecen después de abrir el formulario, alta manual y conflicto, edición de períodos publicados. Se actualizan pruebas anteriores que exigían inmutabilidad total, reemplazada por la protección elegida por el usuario.

Validación inicial: 74 pruebas aprobadas y 1 omitida; una expectativa del texto antiguo de la tabla requirió actualización. Las pruebas de revisiones aprobaron los cinco escenarios. Resultado final de `python -m pytest tests/test_offers.py tests/test_offer_revisions.py tests/test_concurrency.py -q`: 34 pruebas aprobadas. No se ha desplegado esta modificación en PythonAnywhere ni realizado una revisión visual en navegador en esta iteración.
