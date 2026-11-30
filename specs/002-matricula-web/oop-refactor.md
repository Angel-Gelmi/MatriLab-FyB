# Refactorización orientada a objetos

Solicitud aprobada el 30 de noviembre de 2026: integrar POO en la web actual conservando interfaz, datos y comportamiento. Este documento amplía el plan; no incorpora nuevas funciones de usuario.

## Contrato de conservación

- Mismas URL, formularios, mensajes, plantillas y archivos estáticos.
- Mismo esquema SQLite, cuentas, hashes y registros; ninguna migración ni importación real para esta refactorización.
- Reserva de tres horas desde la primera selección, cierre efectivo, confirmación explícita, validación de cupos y cruces, rectificación atómica y permisos sin cambios.
- Parsers Excel existentes conservados; las clases de importación deben participar en las rutas reales, con revisión administrativa previa.

## Diseño

1. `matrilab/domain.py`: usuarios abstractos y roles concretos, bloques horarios y carrito; valores inmutables y comportamiento de dominio.
2. `matrilab/errors.py`: excepciones de negocio derivadas de ValueError para conservar las respuestas actuales.
3. `matrilab/db/repositories.py`: contratos ABC de lectura y escritura; repositorio SQLite que implementa ambos mediante herencia múltiple de interfaces. Conexión encapsulada y transacciones BEGIN IMMEDIATE con rollback. No se utiliza un bloqueo en memoria.
4. `matrilab/services/enrollment.py`: servicio de matrícula independiente de Flask, con repositorio y reloj inyectados. Centraliza selección, reserva, retiro, confirmación, cambio y comprobación de alternativas.
5. `matrilab/imports/workflows.py`: contrato abstracto de importación y estrategias concretas para estudiantes y horarios. Reutiliza los parsers actuales y mueve la aplicación de borradores fuera de las rutas.
6. `app.py`: adaptador HTTP que instancia servicios por solicitud. Mantiene sesiones, CSRF, presentación, redirecciones y mensajes. Los roles se autorizan mediante objetos de usuario.

La herencia múltiple combina dos contratos complementarios de persistencia, no mezcla permisos de Estudiante y Administración. Las funciones utilitarias que no necesitan estado pueden permanecer como funciones. No se añade un ORM ni una dependencia.

## Tareas y aceptación

- [X] POO-01 Registrar inventario y ejecutar regresión de referencia antes de modificar código.
- [X] POO-02 Implementar entidades, errores y repositorio abstracto/concreto; verificar abstracción, roles, cruces contiguos y rollback ante fallos.
- [X] POO-03 Extraer matrícula a un servicio e integrar sus operaciones en las rutas. Pasar pruebas de reserva, cierre, duplicidad, confirmación, alternativas y cambio seguro.
- [X] POO-04 Integrar importadores polimórficos en las rutas de previsualización y aplicación. Conservar formatos, validaciones, cuentas y bloqueo de oferta publicada.
- [X] POO-05 Ejecutar regresión completa, concurrencia y navegador en bases temporales. Comparar hashes de interfaz y base real antes/después.
- [X] POO-06 Documentar mapa de conceptos, rutas de ejecución y evidencia real para la exposición académica.

## Revisión de coherencia

Esta transformación respeta los principios de simplicidad, persistencia, roles y verificación. No cambia los requisitos funcionales aprobados. Riesgos principales: transacciones anidadas, expiración revertida involuntariamente, mensajes diferentes y permisos relajados. Se mantienen las fronteras de transacción y el comportamiento de error, y se prueban fallos intermedios y concurrencia. La lista humana de requisitos (11 marcados y 2 pendientes) permanece sin cambios; continúa la autorización previa de trabajo y no constituye una certificación de esos pendientes.

## Evidencia

### Ampliación al temario completo autorizada

Se conserva como referencia la regresión anterior de 128 pruebas aprobadas. La nueva solicitud autoriza completar privados, setters, super, métodos especiales, composición y serialización. Las listas humanas anteriores siguen intactas (11 marcados y 2 pendientes), con la autorización previa de continuar.

Diseño: CampoNombre encapsula la validación existente de nombres revisados; Agenda crea y posee objetos Horario, concatena bloques con `+` y comprueba cruces. Los mensajes de cambio se forman con `str(Horario)` sin variar su texto. Las excepciones especializadas usan `super()`. El repositorio expresa éxito con `else` y limpieza con `finally`, preservando rollback incluso si commit falla. Un archivo de agenda permite guardar y reconstruir objetos con JSON o pickle limitado a datos primitivos; se usa mediante una utilidad local de exportación de franjas publicadas, sin cuentas, sin restauración en SQLite y sin endpoints nuevos. Se documenta la diferencia entre persistencia principal y exportación auxiliar.

Criterios: mismas pantallas y mensajes, mismos límites, igualdad de ida y vuelta JSON/pickle, rechazo de pickle con referencias ejecutables, fallo de setter sin alterar valor previo, horarios contiguos sin conflicto, conservación de toda reserva ante fallo, interfaz y base real sin modificaciones.

- [X] POO-07 Integrar CampoNombre, Agenda, dunders y super en operaciones existentes.
- [X] POO-08 Añadir contratos y utilidad local de persistencia JSON/pickle, con lectura restringida y pruebas.
- [X] POO-09 Verificar regresión, documentar todos los temas, actualizar extracción académica y evidencia.

Resultado de la ampliación: **141 passed, 1 skipped en 99.51 s**, con `python -m pytest -q --disable-warnings --maxfail=1`. La omisión sigue siendo el Excel externo opcional. Incluye las pruebas anteriores de navegador (320/768/1280 px) y concurrencia, más 13 casos de `test_oop_temario.py`. La selección inicial de POO, mejoras administrativas y concurrencia dio **30 passed en 6.47 s**. `compileall` sin errores. Comparación SHA-256 antes/después y tras reinicio: los 28 archivos de interfaz y la base real no cambiaron; integridad SQLite correcta y sin errores de claves externas. Servidor reiniciado y login HTTP 200. No hay hooks de extensión configurados.

Hay **29 clases propias** en los archivos de aplicación, incluidas ABC, excepciones y la utilidad local. Esta última exporta exclusivamente franjas horarias a JSON/pickle y comprueba la equivalencia al leerlas; no importa matrículas ni sustituye SQLite. La guía explica que algunos métodos especiales también tienen usos de diagnóstico y pruebas. Documentos actualizados: `documentos/POO_Temario_Completo.docx`, PDF y `Codigo_POO_Temario_Completo.txt`; 11 páginas revisadas visualmente, corrigiendo un salto que dejaba un párrafo aislado. Los documentos con nombres anteriores se conservan como etapas históricas.

Verificación del 30 de noviembre de 2026, Python 3.11 en Windows:

- Referencia antes de integrar las clases: `python -m pytest -q --disable-warnings --maxfail=1`: **121 passed, 1 skipped**, 108.59 s.
- Matrícula, concurrencia, expiración y primeras pruebas POO: **45 passed, 1 skipped**, 49.78 s.
- Importaciones de estudiantes, horarios, seguridad Excel y mejoras administrativas: **22 passed**, 8.02 s.
- La primera regresión detectó que la fábrica del servicio leía la sesión al consultar bloques fuera de una solicitud HTTP. Se corrigió con `has_request_context`, conservando el uso desde contexto de aplicación. Verificación específica de oferta y POO: **34 passed**, 5.51 s.
- Regresión final completa: `python -m pytest -q --disable-warnings --maxfail=1`: **128 passed, 1 skipped**, 93.11 s. La omisión es el Excel externo optativo `MATRILAB_REFERENCE_XLSX`, no una prueba de concurrencia o navegador.
- Incluye el recorrido Edge a **320, 768 y 1280 px**, temas claro/oscuro, navegación, matrícula y administración. Incluye **50 estudiantes concurrentes por 10 vacantes**, doble confirmación y cambios simultáneos.
- Las siete pruebas de `tests/test_oop.py` incluyen ejecución sin Flask y fallos SQLite simulados después de liberar el origen o actualizar las selecciones; se conservan matrícula original y reservas, respectivamente.
- `python -m compileall -q app.py matrilab`: sin errores.
- Comparación SHA-256 antes/después: **28 archivos de templates/static sin cambios**, base `instance/matrilab.sqlite` idéntica incluso después del reinicio. `PRAGMA integrity_check`: `ok`; `foreign_key_check`: sin errores. No se publicaron ni importaron datos reales.
- Servidor local reiniciado con `python serve.py`; `GET http://127.0.0.1:5000/login`: **200**.
- No existe `.specify/extensions.yml`; no hay hooks previos o posteriores que ejecutar.

Guía académica: [Guia_POO_Web_Refactorizada.md](../../documentos/Guia_POO_Web_Refactorizada.md). Extracción del código actual en `documentos/POO_Web_Refactorizada.docx`, PDF y TXT; seis páginas revisadas visualmente. Los documentos anteriores se conservan como diagnóstico previo y no representan la arquitectura posterior a esta refactorización.

No se certifican pruebas de uso con participantes, despliegue HTTPS ni los pendientes humanos de otras tareas. Este resultado acredita la refactorización y la regresión ejecutada, no la ausencia absoluta de errores.
