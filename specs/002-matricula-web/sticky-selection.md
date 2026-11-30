# Selección visible y actualización sin navegación

## Referencia visual vigente

Ampliación posterior: navegación de 180 px y selección de 230 px en escritorio para dar más ancho al calendario. «Ampliar horario» oculta temporalmente navegación, resumen y selección, manteniendo filtros y acciones de los cursos. «Volver a matrícula» restaura la distribución sin recargar ni borrar reservas. El modo se conserva al agregar o quitar mediante la actualización parcial. La prueba de navegador verifica mayor altura útil, ausencia de desplazamiento de página y restauración del panel.

La última referencia del usuario reemplaza la franja compartida anterior: en escritorio el encabezado y los indicadores preceden a una barra de filtros de ancho completo; debajo, el horario ocupa la columna principal y la selección una columna derecha de 270–300 px. En pantallas menores de 1100 px se apilan para preservar el ancho legible del calendario. La selección incluye código, curso, horario, ambiente, vencimiento y confirmación.

Se incorpora el filtro Estado: Todos, Disponibles, Pocas vacantes, En mi selección y No compatibles. Se combina con texto, modalidad y día, se conserva tras agregar/quitar y se restablece con Limpiar filtros. No compatibles usa las validaciones existentes de curso/horario; no equivale a inscripción cerrada. Las reservas y su confirmación mantienen las rutas y transacciones originales.

Verificación de esta composición: pruebas de navegador en 320, 768 y 1280 px, filtros, posición lateral y barra superior, contraste claro/oscuro, agregar/quitar sin recarga y confirmación. Las notas de distribución siguientes documentan las iteraciones anteriores.

La selección se muestra antes de la oferta, permanece fija bajo la navegación y se puede contraer. Sus tarjetas horizontales muestran curso, día, horas y la acción de quitar cuando corresponde. El contador procede de las selecciones reales.

Agregar y quitar utilizan los mismos POST, protección CSRF y servicios transaccionales existentes. El navegador recibe la vista actualizada y sustituye únicamente selección, oferta, métricas y horario personal. Conserva filtros, desplazamiento y estado contraído. Las operaciones que requieren confirmación durante la rectificación mantienen ese paso antes del segundo POST.

Los conflictos se calculan en el servidor antes de mostrar la oferta y se vuelven a validar al enviar. Los cursos seleccionados se resaltan; las operaciones incompatibles no se habilitan. Una solicitud en curso impide envíos simultáneos desde este panel. Los errores de conexión no se presentan como una reserva exitosa.

La oferta tiene un único contenedor desplazable; los encabezados permanecen visibles. El aviso al salir se activa también para una reserva recién añadida sin recarga y desaparece al no quedar reservas.

Comprobación automatizada: recorrido Edge a 320, 768 y 1280 px, contraste en ambos temas, agregar y quitar sin recarga (marcador en `window`), resaltado, contraer/expandir, aviso al salir y confirmación final. Se usan bases temporales, no datos reales.

## Ajuste de altura de pantalla

Actualización de prioridad visual: desde 1100 px, resumen y selección comparten una franja superior; el calendario se extiende debajo a todo el ancho útil. La selección conserva sus acciones, vencimiento y navegación horizontal entre cursos. El calendario del estudiante usa 78 píxeles por hora, proporcional también para fracciones de hora; la vista administrativa conserva su escala. Los nombres mantienen 13 píxeles y hasta tres líneas, y los detalles completos siguen en el diálogo. El contador de resultados se integra en la cabecera sin añadir una fila.

La prueba con siete opciones de cursos y una selección verifica en 1280×650 que la sección del horario ocupe al menos el 65 % de la altura de la ventana y que su zona desplazable ocupe al menos el 48 %. Incluye agregar, quitar, contraer, confirmar y contraste en ambos temas.

La matrícula y la consulta de laboratorios usan ahora un espacio de trabajo de altura `100dvh`. El encabezado, los indicadores en línea, la selección y los filtros permanecen fuera del desplazamiento. Solo la oferta utiliza desplazamiento vertical; las demás pantallas mantienen su comportamiento habitual. Confirmar permanece disponible en la cabecera del panel incluso al contraerlo. Los avisos y alternativas se mantienen accesibles.

Verificación con un horario de 08:00 a 20:00: 320×900, 768×900 y 1280×650. El recorrido automatizado comprueba que la página no exceda la altura de la pantalla, que el calendario conserve al menos 120 píxeles visibles, que la selección no se mueva al desplazar el horario y que los encabezados sigan visibles. Resultado: prueba de navegador aprobada, incluidas las operaciones de agregar, quitar y confirmar.
