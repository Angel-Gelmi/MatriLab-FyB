# Contratos funcionales de la aplicación web

Las rutas concretas se definirán al organizar el backend; los contratos cubren formularios y vistas Jinja, no exigen una API pública. Todas las escrituras requieren validación y protección CSRF. Las operaciones protegidas requieren además sesión autenticada y autorización; el inicio de sesión admite una sesión anónima previa al acceso. Los errores no producen cambios parciales salvo la importación de estudiantes, que informa y registra las filas válidas según lo acordado.

| Operación | Actor / entrada | Resultado y fallos |
|---|---|---|
| Iniciar/cerrar sesión | Estudiante: código y contraseña; Administración: cuenta separada | Sesión según rol; error genérico en credenciales inválidas. |
| Cambiar / restablecer contraseña | Estudiante autenticado para sí; Administración tras verificar la identidad por procedimiento institucional | Hash actualizado; restablecimiento al código, cambio posterior opcional. Sin identidad verificada se rechaza. Nunca mostrar contraseña ni hash. |
| Plantilla / importar alumnos | Administración; `.xlsx` con apellidos, nombres, código, celular | Filas nuevas válidas creadas; listado por fila de errores o duplicados, sin cambiar contraseñas existentes. |
| Importar horarios | Administración; `.xlsx` | Borradores con hoja, celda, texto e incidencias; sin publicación automática. Fallo de lectura no publica datos. |
| Revisar y publicar oferta | Administración; período, opciones, bloques, cupos y correcciones | Publicación de oferta completa revisada; errores y conflictos impiden publicación. Edición y adición de horarios publicados rechazadas. |
| Consultar oferta | Estudiante; serie y período activo | Cursos/opciones con vacantes; no reservar al consultar; mostrar modalidad, ubicación, bloques y cupo. |
| Agregar/quitar reserva | Estudiante; opción o selección propia | Reserva o libera cupo atómicamente, con vencimiento común. Rechazo por cierre, cupo, duplicado o cruce; alternativas compatibles cuando proceda. |
| Confirmar matrícula | Estudiante; carrito propio | Confirma todas las reservas vigentes dentro de fechas o no cambia ninguna; su propia reserva ya ocupa plaza y no necesita otra vacante. |
| Rectificar | Estudiante; agregar, retirar o cambiar una opción propia | Cada operación requiere confirmación; cambio solo dentro del curso y mantiene origen si falla. Permite primer ingreso durante rectificación. |
| Horario personal | Estudiante; período actual | Solo selecciones propias; diferenciar confirmadas y reservas; horario confirmado incluye todos los bloques de cada opción. |
| Exportar matrícula | Administración | `.xlsx` bajo demanda, agrupado por curso/grupo, apellidos/nombres/código; sin celulares ni reservas pendientes. |
| Preparar semestre | Administración; datos del nuevo período | Acción explícita con alcance visible; reemplaza horarios y elimina matrículas previas según especificación, sin eliminar cuentas ni contraseñas; fallo revierte. |

## Validaciones transversales

- Información ambigua importada nunca se interpreta silenciosamente como confirmada; códigos y vacantes se vuelven a verificar al operar.
- En el instante de vencimiento o cierre la reserva ya no se puede confirmar. Si dos personas compiten por el último cupo, solo una puede obtenerlo.
- Cada bloque de una opción conjunta participa en la detección de cruces. `inicio < otro.fin` y `otro.inicio < fin` en el mismo día implica cruce; extremos iguales no se cruzan.
- Las cuentas son privadas: un estudiante no modifica ni consulta los datos de otro ni accede al reporte administrativo.
