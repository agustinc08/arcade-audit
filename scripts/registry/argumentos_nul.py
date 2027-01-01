"""Ejemplo reproducible de identidad por argumentos. Sólo usa procesos sintéticos."""
def identidad(argv, binario, contenido, opciones):
    campos = argv.split(b'\0')
    esperado = [binario, contenido, *opciones, b'']
    return campos == esperado

if __name__ == '__main__':
    esperado = (b'visor', b'contenido.prueba', (b'--pantalla-completa',))
    assert identidad(b'visor\0contenido.prueba\0--pantalla-completa\0', *esperado)
    assert not identidad(br'visor\0contenido.prueba\0--pantalla-completa\0', *esperado)
    assert not identidad(b'visor\0otro.prueba\0--pantalla-completa\0', *esperado)
    assert not identidad(b'visor\0contenido.prueba\0--pantalla-completa\0--extra\0', *esperado)
