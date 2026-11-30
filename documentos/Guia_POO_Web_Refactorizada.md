# POO en la web actual de MatriLab FyB

Esta guía corresponde a la refactorización del 30 de noviembre de 2026. Las clases participan en las operaciones reales de la web. Los informes anteriores describen el estado previo a esta refactorización y no deben usarse como descripción del código actualizado.

## Qué se conserva

Se mantienen Flask, SQLite, openpyxl, las URL, las plantillas, CSS, JavaScript y el esquema de datos. No se trasladaron datos al prototipo de consola ni se borraron cuentas o matrículas. Las clases reorganizan la implementación de las reglas existentes.

## Mapa para la exposición

| Tema | Código real | Uso en la web |
|---|---|---|
| Clases y objetos | `matrilab/domain.py`: Usuario, Estudiante, Administrador, Horario, Carrito, Seleccion, Reserva, Matricula | Autorización, comparación de bloques, plazo de reserva y retiro. |
| Encapsulamiento | `ServicioMatricula._repositorio`, `_estudiante_id`, `_reloj`; `RepositorioSQLite._conexion` | Las rutas solicitan operaciones al servicio y el repositorio controla la transacción. El guion bajo indica uso interno por convención, no privacidad absoluta. |
| ABC y métodos abstractos | Usuario.rol, Seleccion.permite_retiro, ImportadorExcel.preparar/aplicar y contratos de repositorio | Las subclases deben implementar esos miembros para poder instanciarse. |
| Herencia simple | Estudiante/Administrador derivan de Usuario; Reserva/Matricula de Seleccion | Se reutiliza identidad y se especializan permisos o reglas de retiro. |
| Herencia múltiple | RepositorioSQLite deriva de RepositorioLectura y RepositorioEscritura | El adaptador satisface dos contratos complementarios. No se mezclan los permisos de los roles. |
| Polimorfismo | Reserva/Matricula.permite_retiro e ImportadorEstudiantes/ImportadorHorarios.preparar/aplicar | La misma operación ejecuta el comportamiento del objeto concreto. |
| Excepciones | `matrilab/errors.py`: ErrorMatricula, CupoAgotado, CruceHorario, CursoDuplicado, PeriodoCerrado, ReservaVencida | Rechazo de operaciones inválidas conservando los mensajes de la web y el rollback. |
| Archivos | `matrilab/imports/workflows.py`, `students.py` e `importer.py` | Lectura y escritura real de XLSX con openpyxl, conservando los parsers actuales. |
| Persistencia | `matrilab/db/repositories.py` | SQLite, BEGIN IMMEDIATE, commit y rollback. |
| Composición e inyección | `app.enrollment_service()` | Construye el servicio con repositorio y reloj. Cada solicitud conserva su propia conexión. |

## Ejecución de una reserva

1. El estudiante envía el formulario existente a `/agregar/<id>`.
2. `login_required` obtiene el rol de la base, construye un Usuario concreto y verifica `permite('student')`. Continúan los controles de sesión y CSRF.
3. La ruta crea `ServicioMatricula(RepositorioSQLite(db()), session.get('user_id'), now)` y llama a `agregar`.
4. El repositorio inicia una transacción. El servicio procesa vencimientos, comprueba fechas, cupo, duplicidad y todos los bloques horarios.
5. Si no hay carrito abierto, `Carrito.nuevo` fija tres horas limitadas por el cierre. Si lo hay, reutiliza su plazo.
6. Se registra la reserva, se confirma la transacción y Flask muestra el mismo mensaje y pantalla. Un fallo revierte la operación.

## Confirmación y rectificación

`confirmar` revalida cada reserva antes de confirmar el carrito completo. Si venció, conserva la liberación de sus plazas. `cambiar` comprueba titularidad y mismo curso antes de sustituir la selección en una sola transacción. Un fallo después de marcar el origen como cambiado revierte esa marca y conserva su matrícula.

En `quitar`, Reserva permite el retiro durante matrícula y Matricula durante rectificación. El método polimórfico `permite_retiro` expresa esa diferencia; el servicio sigue comprobando semestre, titularidad y confirmación explícita.

## Importación polimórfica

`importador_para('students')` y `importador_para('schedule')` devuelven objetos distintos con el contrato ImportadorExcel. Las rutas de carga llaman a `preparar`; la revisión llama a `aplicar` después de comprobar propietario, vencimiento, cambios concurrentes y confirmación. Los horarios publicados permanecen bloqueados.

## Alcance académico

Una función utilitaria no necesita convertirse en clase para que la aplicación use POO. Las rutas HTTP, parsers y algunas tareas administrativas siguen siendo funciones cuando no necesitan estado propio. La lógica central de matrícula y los contratos de importación y persistencia utilizan las clases documentadas. No se sustituyó SQLite por almacenamiento en memoria.

Las clases de dominio no modifican por sí solas las filas: los cambios pasan por los servicios y transacciones. La herencia no sustituye la autorización en servidor.

## Evidencia verificable

### Ampliación al temario completo

El sistema combina programación procedural (rutas y funciones utilitarias), orientada a objetos (dominio, servicios, repositorios e importadores) y funciones usadas como dependencias (reloj inyectado). No es necesario eliminar las funciones para aplicar POO.

| Punto del temario | Implementación y explicación |
|---|---|
| Atributos y métodos públicos | `Horario.dia`, `inicio`, `fin` y `se_cruza_con`; el código cliente puede consultarlos. |
| `self` y constructor | `ServicioMatricula.__init__` recibe y conserva repositorio, estudiante y reloj; `self` es la instancia que recibe la llamada. |
| Protegidos | `_repositorio`, `_reloj`, `_conexion`: convención de uso interno, no prohibición de acceso. |
| Privados | `CampoNombre.__valor` y `Agenda.__horarios` usan name mangling; Python no garantiza privacidad absoluta. |
| Getter y setter | `CampoNombre.valor` tiene `@property` y `@valor.setter`. La corrección de nombres en la revisión Excel pasa por esa validación. No se añaden métodos get/set redundantes. |
| Contrato | CampoNombre acepta texto no vacío de hasta 150 caracteres tras strip; una asignación fallida conserva el valor previo. Agenda suma sin modificar operandos y conserva orden/duplicados. ArchivoAgenda valida estructura, versión e intervalos antes de reconstruir objetos. |
| ABC | Usuario, Seleccion, ImportadorExcel, los repositorios y SerializadorAgenda definen contratos abstractos. ABC exige implementación; no verifica automáticamente todas las reglas semánticas. |
| Herencia y override | Estudiante es Usuario; Reserva es Seleccion. Sus propiedades o métodos sobrescritos cambian el comportamiento concreto. |
| `super()` | CupoAgotado y CruceHorario llaman al constructor heredado para conservar el mensaje y los argumentos de la excepción. |
| Herencia múltiple y MRO | `RepositorioSQLite → RepositorioLectura → RepositorioEscritura → ABC → object`. Verificable con `RepositorioSQLite.__mro__`. No hay dos roles mezclados. |
| Composición | Agenda crea y posee copias inmutables de Horario. Los cambios posteriores en el objeto de entrada no cambian sus franjas. Es una relación de propiedad del modelo; Python no impone destrucción simultánea si existen otras referencias. |
| Agregación | ServicioMatricula recibe un repositorio que puede existir fuera de él; ArchivoAgenda recibe un serializador. |
| Duck typing | Agenda acepta entradas con `dia`, `inicio`, `fin`; el servicio utiliza operaciones del repositorio sin comprobar su clase concreta. Las pruebas incluyen objetos de otro tipo con esa interfaz. |
| `__str__` | Horario forma el texto de la confirmación de cambio exactamente como antes. Agenda forma la salida legible de la utilidad local. |
| `__repr__` | Agenda devuelve una representación técnica con sus Horario para inspección. |
| `__eq__` | Agenda compara sus franjas, incluido orden y duplicados; la exportación verifica que lo leído sea igual a lo guardado. Horario conserva igualdad generada por dataclass. |
| `__add__` | Une agenda principal y bloques adicionales para comprobar cruces; devuelve una agenda nueva. No significa matricular ni fusionar cursos. |
| `__len__` | Cuenta bloques en la exportación local. |
| Excepciones | `CupoAgotado → ErrorMatricula → ValueError → Exception → BaseException`. Se conservan los textos de la web. |
| `try/except/else/finally` | El repositorio captura fallos del bloque, confirma en else y revierte cualquier transacción todavía abierta en finally, incluido un fallo al confirmar. No cierra la conexión ajena. |
| Archivos de texto y JSON | La configuración existente lee/escribe texto; ArchivoAgenda guarda JSON codificado en UTF-8 y reconstruye sus objetos. |
| Pickle | SerializadorPickle guarda datos primitivos de Agenda y reconstruye objetos validados con un Unpickler que rechaza clases, funciones y referencias persistentes. Solo utilidad local, sin carga pickle en formularios. |

### Uso local de la persistencia auxiliar

Desde la raíz del proyecto, elige una ruta nueva para cada exportación:

```powershell
python -m matrilab.agenda_archivo exportar instance/agenda.json --formato json
python -m matrilab.agenda_archivo leer instance/agenda.json --formato json
python -m matrilab.agenda_archivo exportar instance/agenda.pkl --formato pickle
python -m matrilab.agenda_archivo leer instance/agenda.pkl --formato pickle
```

La exportación consulta la base en modo de solo lectura y toma las franjas publicadas del semestre actual. Conserva día, inicio y fin; no incluye identidad del estudiante, contraseña, curso, docente, cupos ni matrículas. Sirve para persistir y comparar agendas, no para restaurar el sistema ni sustituir su reporte Excel. No sobrescribe archivos existentes. JSON y pickle representan el mismo objeto de dominio; SQLite sigue siendo la persistencia principal. Solo se deben abrir archivos locales de procedencia conocida, incluso con el lector restringido.

Las pruebas de esta ampliación están en `tests/test_oop_temario.py`. La comprobación de ida y vuelta demuestra equivalencia de valores; no se conserva la identidad en memoria del objeto original.

- `tests/test_oop.py`: servicio sin Flask, contratos, roles, retiro polimórfico, errores específicos y rollback ante fallos intermedios.
- `tests/test_app.py` y `tests/test_concurrency.py`: flujos HTTP y competencia por vacantes.
- `tests/test_student_list_format.py` y `tests/test_admin_improvements.py`: libros sintéticos, revisión y confirmación.
- `tests/test_browser.py`: navegador a 320, 768 y 1280 píxeles, navegación, temas, contraste y matrícula.
- `specs/002-matricula-web/oop-refactor.md`: alcance y resultados de esta refactorización.

Ejecutar `python -m pytest -q`. Las pruebas usan bases temporales; no requieren modificar las matrículas reales.
