# Solicitudes de Arcade Manager Mobile

Los operadores y administradores ya vinculados pueden registrar una prioridad de juego o consola, una recertificación o una solicitud de reparación. El invitado consulta el estado general. Las solicitudes se reservan sólo para un trabajo aceptado por el planificador. Una solicitud pendiente o diferida puede cancelarse. Una vez reservada se deja completar o se usa la pausa normal del gabinete con restauración.

Hay estados de cola, ejecución, resultado, aplazamiento, cancelación y rechazo. El diagnóstico describe por qué no se admitió una solicitud. El servidor impide solicitar dos acciones activas sobre el mismo juego. Se mantienen las protecciones de sesión, rol, origen y CSRF.

La recertificación utiliza un recibo digital anterior, verifica que medio y perfil coincidan y añade un intento. Si falla, conserva el certificado anterior. La reparación requiere un procedimiento específico ya validado para el diagnóstico. Una protección activa, una incompatibilidad o una dependencia faltante impiden el lanzamiento, incluso cuando existe una prioridad administrativa.

Los arranques se hacen con el supervisor único. La verificación de un reinicio físico exige una vía independiente de reconexión antes de apagar la máquina.
