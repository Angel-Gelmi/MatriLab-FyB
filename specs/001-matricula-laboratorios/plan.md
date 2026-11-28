# Plan técnico

Flask con plantillas HTML, SQLite transaccional y openpyxl. Las escrituras de cupos usan transacciones inmediatas. Horas de ventanas en America/Lima; timestamps UTC. La importación produce borradores con origen y jamás publica automáticamente. Sesiones con contraseñas hash y protección CSRF. SQLite está pensado para despliegue en una sola instancia con almacenamiento persistente; un despliegue de múltiples instancias requiere una base transaccional compartida.

Componentes: app.py (rutas y dominio), importer.py (Excel), templates/ y static/, pruebas de integración y README. El archivo de consola original se conserva en su ubicación.

## Diseño de implementación y orden

1. **Fundación**: mantener la aplicación existente Flask, configuración separada de
   secretos y base SQLite persistente; inicialización explícita de administrador.
2. **Oferta**: leer todas las hojas `.xlsx` con openpyxl, respetar rangos combinados,
   guardar origen y valores sin interpretar; presentar borradores editables antes de
   publicación. El ejemplo contiene cinco hojas y una sección virtual; la prueba
   debe comprobar resultados sobre el archivo de referencia disponible localmente.
3. **Períodos y cuentas**: administrar semestre, ventanas en hora de Lima, estudiantes
   y roles. Almacenar contraseñas con hash; validar CSRF y permisos en el servidor.
4. **Cupos y selección**: calcular disponibilidad incluyendo reservas vigentes y
   matrículas confirmadas. Serializar comprobación y escritura en transacciones
   SQLite; validar duplicados de curso, cruces y fechas dentro de la transacción.
5. **Ciclo de reserva**: guardar el vencimiento común de tres horas desde el primer
   grupo, liberar por expiración o cierre de matrícula y permitir quitar sin dejar
   plazas bloqueadas. Confirmar de forma atómica solo si sigue permitido.
6. **Rectificación**: validar período, propietario, mismo curso, vacante y compatibilidad;
   modificar la matrícula anterior y la nueva en una sola transacción.
7. **Interfaz**: catálogo por serie, alternativas, avisos de vencimiento y salida,
   resumen y horario semanal; administración de importaciones, borradores y fechas.
8. **Verificación**: pruebas de importación, permisos, vencimiento, concurrencia,
   cierre, confirmación, cambios y recorridos en navegador móvil y escritorio.
9. **Entrega**: guía de inicialización y respaldos, revisión de seguridad y de
   ejecución local. El despliegue público requiere elección de infraestructura;
   no se presupone un servicio, proveedor de WhatsApp ni base multiinstancia.

## Datos y relaciones

Usuario (rol y código), configuración de período (fechas), opción publicada o
borrador (curso, serie, grupo, ubicación, día, horas, cupo y origen), carrito con
vencimiento y selección reservada o confirmada. Las relaciones y restricciones
deben impedir sobrecupo, duplicidad de curso y pérdida de la matrícula anterior.

## Riesgos que deben verificarse

- Los horarios reales pueden tener estructuras distintas al archivo de ejemplo;
  ninguna importación debe publicar automáticamente resultados dudosos.
- El horario local de Lima debe convertirse de forma consistente al almacenar y
  comparar fechas; probar límite exacto de expiración y cierre.
- SQLite permite una instalación sencilla de una sola instancia con disco persistente;
  para escalar a varias instancias se necesita una base compartida transaccional.
- La revisión inicial no equivale a auditoría de seguridad ni prueba de carga.
