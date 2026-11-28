# Guía de validación de MatriLab

Sigue las instrucciones de instalación y creación del administrador en el
[README](../../README.md). Usa una base y cuentas de prueba; conserva los datos
existentes y no ejecutes reinicializaciones destructivas.

1. Importa el Excel de ejemplo y verifica las cinco hojas, origen y modalidad virtual.
2. Revisa un borrador, completa grupo, serie y vacantes y publícalo.
3. Abre matrícula y registra estudiantes de prueba con cuentas separadas.
4. Reserva cursos compatibles de distintas series y comprueba que el vencimiento no
   cambia al agregar otro. Comprueba aviso y conservación al salir y volver.
5. Prueba última vacante concurrente, conflicto y alternativas; confirma antes de
   vencer. Vuelve a probar con reserva vencida y con matrícula cerrada.
6. Abre rectificación: comprueba agregar, quitar y cambiar al mismo curso; provoca
   un cambio fallido y verifica que se conserva la plaza anterior.
7. Consulta el horario personal y comprueba permisos de estudiante y administración.
8. Repite recorridos con teclado, a 360 px y en escritorio; registra observaciones.
9. Ejecuta `python -m pytest -q` y anota resultados y limitaciones en validation.md.

No utilizar datos personales reales ni considerar este documento una aprobación de
despliegue. La sección virtual y las celdas ambiguas requieren revisión humana.
