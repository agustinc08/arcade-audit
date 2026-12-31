# Certificación digital con guardia continua

Un alcance de prueba se admite mediante identidad física, configuración efectiva
del emulador, contenido y ausencia de entradas especiales. La admisión de otro
core exige evidencia independiente. Un eje que carece de asignación en un perfil
sigue registrándose en HID y evdev.

La comprobación inicial requiere 30 minutos de inactividad observada. El mismo
monitor permanece activo durante el lote, entre lanzamientos y hasta que se
verifican las restauraciones. Los cambios de dispositivo, las pulsaciones reales,
la pérdida de vigilancia y los cambios de configuración invalidan la sesión.

La prueba de arranque exige proceso identificado, configuración efectiva,
actividad visual, audio del proceso en la salida HDMI, retorno al menú y estado
protegido intacto. Las partidas se aíslan del runtime de prueba. La jugabilidad
física se registra por separado.

El módulo de cola usa transacciones para mantener los intentos. Un resultado
terminal recuperable evita repetir un juego si hay una interrupción entre
la comprobación y el registro. El módulo forma parte de la infraestructura
de pruebas y requiere la política local de admisión, vigilancia y restauración.

