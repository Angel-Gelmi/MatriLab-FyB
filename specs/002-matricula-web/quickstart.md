# Guía de validación local

Esta guía describe la validación prevista tras implementar el plan; algunos flujos todavía no existen en el prototipo. No ejecutar cambios de semestre contra datos reales durante las pruebas.

## Preparación en Windows

En PowerShell, desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Usar una base aislada en una carpeta temporal, con `MATRILAB_DB`, y un secreto de pruebas por entorno. La inicialización y el arranque disponibles actualmente están en `README.md`; no se deben ejecutar comandos de limpieza sobre la base existente. Las migraciones y comandos finales se documentarán al implementarlos.

## Recorridos que deberán pasar

1. Crear una cuenta administrativa de pruebas. Generar la plantilla de estudiantes; importar filas válidas e inválidas y verificar errores, duplicados y contraseñas preservadas.
2. Importar un libro ficticio con varias hojas, celdas combinadas y clases virtuales. Revisar datos y duplicados sospechosos con sus orígenes, resolverlos, agrupar bloques, definir cupos y publicar toda la oferta; comprobar que no se puede modificar tras publicar. Rechazar libros malformados o fuera de los límites y comprobar que textos de apariencia de fórmula se exportan como texto.
3. Con estudiantes ficticios, reservar opciones de dos series y comprobar el horario, la cuenta de vacantes, los cruces y las alternativas. Dos conexiones compiten por la última vacante: solo una obtiene plaza.
4. Con reloj controlado, cerrar sesión y regresar; comprobar que el plazo no se reinicia, que vence a las tres horas o al cierre y que no depende del regreso de un estudiante. Adelantar y ampliar el cierre: el primero puede acortar el plazo y el segundo no lo amplía ni revive reservas. Confirmar antes, incluso al ocupar la última plaza reservada, y rechazar en el instante de vencimiento. Tras confirmar, rechazar nuevas selecciones fuera de rectificación.
5. Abrir rectificación y comprobar alta inicial tardía, cambio y retiro con confirmación individual; ante destino lleno o fallo, conservar la plaza original.
6. Descargar como Administración el Excel agrupado por curso/grupo, antes y después del cierre: incluir solo confirmadas y excluir celulares y reservas.
7. En una base exclusivamente desechable, preparar el siguiente semestre y comprobar la eliminación de matrículas anteriores, el reemplazo de horarios y la conservación de cuentas y contraseñas. Verificar copia protegida, recuperación controlada y eliminación al cumplir siete días, aun sin acceso de estudiantes.
8. Comprobar acceso denegado entre roles y estudiantes, CSRF en ingreso y formularios, hashes y negativa de restablecimiento si no se verificó la identidad.
9. Verificar los criterios de accesibilidad de la Historia 6 a 320 y 1280 píxeles, incluido teclado, foco, etiquetas, errores y contraste. Realizar SC-006 con al menos cinco participantes: al menos cuatro completan el recorrido sin ayuda, y registrar método y resultados.

Guardar resultados y entorno de pruebas. Antes de cualquier despliegue real deben revisarse HTTPS, secreto estable, límites de intentos, persistencia, limpieza programada, respaldo y política de eliminación.
