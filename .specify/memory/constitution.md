<!--
Sync Impact Report
- Versión: 1.0.0 (propuesta) → 1.1.0 (propuesta); ampliación de principios.
- Principios reorganizados en doce; se explicitan roles, calidad y GitHub.
- Se conservan las restricciones de reservas, rectificación y supervisión del Excel.
- Sin secciones eliminadas. Pendiente: fecha de ratificación por el propietario.
-->

# Constitución de MatriLab-FyB

## Core Principles

### I. Simplicidad
La primera versión debe completar los flujos esenciales de matrícula de laboratorios
de Farmacia y Bioquímica, sin añadir complejidad que no responda a un requisito.

### II. Desarrollo guiado por especificaciones
Todo cambio funcional debe seguir Constitution, Specify, Clarify, Plan, Tasks,
Analyze e Implement. Ninguna funcionalidad se implementará sin estar especificada.

### III. Roles separados
Estudiante y Administración deben tener permisos definidos y aplicados en el
servidor. Cada estudiante solo puede gestionar su propia matrícula.

### IV. Persistencia real
Usuarios, cursos, horarios, cupos, reservas y matrículas deben almacenarse en una
base de datos real. Debe existir un procedimiento documentado de recuperación.

### V. Integridad
El sistema debe impedir cruces de horarios, matrículas duplicadas en un mismo curso
y reservas que excedan el cupo disponible.

### VI. Reservas consistentes
La reserva, confirmación, vencimiento y liberación deben ser consistentes ante
operaciones simultáneas y fallos. Al cambiar de grupo, la vacante anterior se
conserva hasta confirmar la nueva.

### VII. Seguridad
Las funciones administrativas deben exigir autenticación y autorización. Las
entradas se validarán en el servidor, las contraseñas se guardarán con hash seguro y
los secretos permanecerán fuera del código. Solo se recopilarán los datos necesarios.

### VIII. Importación supervisada
La información extraída del Excel debe quedar disponible para revisión y corrección
por Administración antes de publicarse. Los datos ambiguos conservarán su origen.

### IX. Experiencia de usuario
La interfaz debe estar en español, ser clara y accesible, adaptarse a celulares y
computadoras, y ofrecer etiquetas, foco visible y mensajes comprensibles.

### X. Verificación
Cada requisito funcional debe incluir criterios de aceptación comprobables. Las
funciones críticas, incluidos cupos, concurrencia, horarios y permisos, deben contar
con pruebas automatizadas y resultados verificables.

### XI. Calidad
El código debe organizarse por responsabilidades y reutilizar componentes cuando
ello reduzca duplicación y facilite su mantenimiento.

### XII. Control de versiones
Los cambios deben registrarse mediante Git y mantenerse en GitHub. Toda publicación
o envío a un repositorio remoto requiere la autorización aplicable.

## Restricciones del producto

Administración define las fechas de matrícula y rectificación. El carrito reserva
vacantes durante tres horas desde la primera selección, sin superar el cierre de
matrícula; los grupos llenos no se ofrecen como disponibles. Los avisos por WhatsApp
requieren definir el proveedor y sus condiciones.

## Flujo de desarrollo y calidad

La especificación define actores, reglas y aceptación; el plan, arquitectura y datos;
las tareas ordenan el trabajo. Analyze revisa la coherencia antes de Implement. Cada
entrega debe registrar sus verificaciones y declarar los requisitos aún pendientes.

## Governance

Esta constitución es una propuesta hasta su ratificación por el propietario. Toda
modificación debe indicar su motivo e impacto, revisar los artefactos afectados y
actualizar la versión: MAJOR para cambios incompatibles, MINOR para ampliaciones y
PATCH para aclaraciones. Cada entrega debe revisar su conformidad con estos principios.

**Version**: 1.1.0 | **Ratified**: TODO(RATIFICATION_DATE): pendiente de aprobación | **Last Amended**: 2026-11-27
