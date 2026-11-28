# Registro de implementación

## Preparación

- Se conserva el prototipo Flask, sus plantillas, el importador y la base existente. Las pruebas deben utilizar bases temporales.
- El prototipo ofrece sesiones, CSRF, carga inicial de Excel y operaciones SQLite, pero necesita migraciones, revisión y publicación de oferta completa, bloques múltiples, protección adicional de acceso y demás tareas del plan.
- Se ha creado una estructura de paquetes sin desplazar las rutas existentes y un generador de libros ficticios portátil.
- Comprobación de preparación: dependencias y paquetes importables; los libros ficticios se generan y el horario se lee con celdas combinadas y modalidad virtual. La suite existente terminó con 11 pruebas aprobadas.
- La ratificación de la constitución y el procedimiento institucional concreto de verificación de identidad siguen pendientes. No se ha autorizado utilizar datos reales.

Los resultados de cada fase y sus limitaciones se registrarán aquí conforme se completen.

## Fundamentos: avance parcial

- La conexión SQLite se comparte mediante `matrilab/db/connection.py`: cada solicitud usa una conexión propia con claves externas y espera acotada. Se proporciona un contexto de transacción inmediata que confirma o revierte ante fallos.
- Pruebas: tres casos nuevos de conexión y transacción aprobados; las once pruebas existentes siguen pasando. El esquema versionado y la migración segura aún no están implementados: la fase 2 y las fases posteriores permanecen pendientes.
- Se preparó un ejecutor genérico de migraciones con copia previa, versiones y reversión transaccional, probado con tres casos de una base ficticia. No está conectado al prototipo ni contiene todavía la migración del esquema real; se deben detener otros procesos escritores al usarlo. La protección y eliminación de copias a siete días siguen pendientes.
- Verificación conjunta posterior: `python -m pytest -q` terminó con 17 pruebas aprobadas. No se ejecutó una migración contra la base existente.
