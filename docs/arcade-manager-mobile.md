# Arcade Manager Mobile

El Manager conserva el acceso por HTTPS y la vinculación local por TV. El servidor concede los permisos de Invitado, Operador o Administrador. Una segunda acreditación por dispositivo habilita la sesión administrativa. Las claves se almacenan por huella y pueden revocarse. El navegador utiliza los mismos controles de origen y sesión y un valor CSRF para los POST.

El proceso web conserva su confinamiento. Un canal local dedicado acepta un conjunto fijo de operaciones y vuelve a comprobar la credencial de sesión y el rol. Pausa y reanudación utilizan el control del coordinador existente, con confirmaciones de un solo uso. La base administrativa registra las solicitudes y el resultado. Las solicitudes de prioridad y reparación requieren que exista una interfaz autorizada del planificador antes de aplicarse.

La comprobación de navegador usa una réplica. La de producción verifica HTTPS, rechazo anónimo, límites del invitado, confirmación, pausa, reanudación y preservación del historial.

## Adaptadores y encendido

Las matrices distinguen presencia de contenido, arranque, evidencia audiovisual, restauración y jugabilidad. Los emuladores de escritura compleja deben demostrar las rutas efectivas de cada proceso y su aislamiento. La admisión en el catálogo de EmulationStation no concede acceso a la cola de certificación.

Se conserva la verificación del servicio existente y la comprobación separada después de un encendido real. Una prueba de reinicio requiere una vía de recuperación independiente.
