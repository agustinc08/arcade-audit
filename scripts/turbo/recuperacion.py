"""Prioridad de restauración y recuperación del ejecutor digital."""
HUMANA = frozenset(('ENTRADA_REAL','ENTRADA_HID_O_LONGITUD','AXIS','INPUT',
                   'FOCO','USO_HUMANO','HELD_INPUT','OFF_CENTER','ES_NOT_FOREGROUND'))
REQUIERE_REVISION = frozenset(('PERDIDA_HID','REGISTRO_HID','LECTOR_NO_FIABLE','COLA_HID_ATRASADA','SYN_DROPPED','RESTAURACION','CIERRE','PROCESO_INCORRECTO','PROCESO_AJENO',
                             'ALCANCE_EFECTIVO','ALCANCE_INVALIDADO'))
ADMITE_REPOSO_NUEVO = HUMANA | {'PAUSA','ESCALADO_EN_REVISION'}


def resolver_cierre(restaurada, causa, evento, pausa):
    if not restaurada:
        return 'RESTAURACION'
    if causa in REQUIERE_REVISION:
        return causa
    if evento:
        return evento
    if pausa:
        return 'PAUSA'
    return causa


def estado_interrupcion(motivo):
    return 'INTERRUPTED' if motivo in HUMANA | {'PAUSA'} else 'SAFETY_BLOCKED'


if __name__ == '__main__':
    assert resolver_cierre(False, None, 'ENTRADA_REAL', True) == 'RESTAURACION'
    assert resolver_cierre(True, 'CIERRE', 'ENTRADA_REAL', True) == 'CIERRE'
    assert estado_interrupcion('FOCO') == 'INTERRUPTED'
    assert 'RESTAURACION' not in ADMITE_REPOSO_NUEVO
    assert 'PERDIDA_HID' in REQUIERE_REVISION
    assert 'REGISTRO_HID' not in ADMITE_REPOSO_NUEVO
