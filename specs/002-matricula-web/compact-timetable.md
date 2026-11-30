# Horario académico compacto

Solicitud: conservar las operaciones de matrícula y mejorar la lectura del horario.

- Escala uniforme de 96 píxeles por hora (antes 150), también para intervalos parciales.
- Columnas flexibles con mínimo legible; desplazamiento horizontal del calendario en pantallas estrechas, nunca dentro de tarjetas.
- Nombre sin división de palabras, hasta tres líneas; texto completo en el detalle.
- Código y horario juntos; docente y ambiente visibles si la duración del bloque permite alojarlos. Los bloques muy breves conservan el detalle completo al pulsarlos.
- Etiquetas discretas y tonos suaves estables por código, con variantes oscuras.
- El detalle puede consultarse con inscripción cerrada o con una selección existente. Agregar sigue deshabilitado en esos casos; las validaciones del servidor no cambian.
- Sin cambios en datos, cupos, reservas ni confirmaciones.

Verificación: pruebas de escala y recorrido Edge a 320, 768 y 1280 píxeles, contraste claro/oscuro, filtros, selección y confirmación. Capturas en `.test-artifacts/student-*.png`.
