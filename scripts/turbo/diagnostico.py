"""Clasificador sin acceso a la biblioteca.

REPAIRABLE es una sugerencia. Una segunda etapa local debe verificar el recibo,
el registro, la versión histórica, la identidad del medio y del core, el respaldo y
el límite de reintentos. Un cambio de diagnóstico nunca concede una certificación.
"""
import re
ORIGENES = {'PULSE_FLUJO_ATRIBUIDO', 'NODO_PIPEWIRE_ATRIBUIDO'}

def _frames(result):
    return {r['frame_sha256'] for r in result.get('imagen', []) if r.get('status') == 'VISUAL_ACTIVITY'
            and re.fullmatch('[a-f0-9]{64}', r.get('frame_sha256') or '')}


def _audible(result, require_owner=False):
    return sum(row.get('muestras', 0) >= row.get('con_senal', 0) >= 25
               and (not require_owner or row.get('origen') in ORIGENES)
               for row in result.get('audio', []))


def diagnosticar(result, log=''):
    """Solo identifica observaciones. La causa del silencio del juego requiere evidencia adicional."""
    reason = str(result.get('motivo', ''))
    if result.get('estado') == 'SAFETY_BLOCKED' or not result.get('restauracion') or not result.get('regreso_es'):
        return 'SAFETY_BLOCKED', 'RESTAURACION' if not result.get('restauracion') else 'SIN_DIAGNOSTICO'
    if reason.startswith(('DEPENDENCIA', 'BIOS_', 'MISSING_ROM_MEMBER', 'ROM_NOT_PRESENT')):
        return 'NEEDS_DEPENDENCY', 'DEPENDENCIA'
    if reason.startswith(('CONTROLADOR_ESPECIAL', 'MANDO_EXTERNO')):
        return 'NEEDS_CONTROLLER', 'CONTROL_ESPECIAL'
    if reason.startswith(('ADAPTER_NOT_READY', 'ADAPTADOR')):
        return 'NEEDS_ADAPTER', 'ADAPTADOR'
    if reason in ('ES_CORE_INCOMPATIBLE_EXTENSION', 'ROMSET_BAD', 'CHD_HEADER_INVALID'):
        return 'INCOMPATIBLE', 'INCOMPATIBLE'
    if not result.get('arranque'):
        return 'MANUAL_REVIEW', 'SIN_EMULADOR'
    if reason not in ('AV_INSUFICIENTE', 'AUDIO_INSUFICIENTE', 'AUDIO_SIN_CAPTURA',
                      'IMAGEN_SIN_VARIACION', 'IMAGEN_Y_AUDIO_INSUFICIENTES'):
        return 'MANUAL_REVIEW', 'SIN_DIAGNOSTICO'
    frames = result.get('imagen', [])
    if len(_frames(result)) < 2:
        if frames and all(item.get('status') == 'BLACK_SCREEN_SUSPECT' for item in frames):
            return 'MANUAL_REVIEW', 'IMAGEN_NEGRA'
        return 'MANUAL_REVIEW', 'IMAGEN_SIN_VARIACION' if _audible(result) >= 2 else 'AUDIO_IMAGEN_INSUFICIENTES'
    samples = [r for r in result.get('audio', []) if r.get('muestras', 0) > 0]
    if (result.get('system') == 'gba' and result.get('core') == 'mgba' and len(samples) <= 1
            and len(frames) >= 5 and log.count('[PulseAudio] Requested') >= 2
            and all(f'Sample rate: {rate}.00 Hz.' in log for rate in (32768, 65536))
            and not result.get('medicion_version') and not result.get('reparacion')):
        return 'REPAIRABLE', 'REINICIO_FLUJO_GBA'
    if not samples:
        return 'MANUAL_REVIEW', 'AUDIO_SIN_CAPTURA'
    if len(samples) < 2:
        return 'MANUAL_REVIEW', 'CAPTURA_INCOMPLETA'
    if all(r.get('pico') == 0 for r in samples):
        return 'MANUAL_REVIEW', 'SILENCIO_DIGITAL'
    return 'MANUAL_REVIEW', 'AUDIO_INSUFICIENTE' if _audible(result) < 2 else 'CONFIGURACION'

if __name__ == '__main__':
    assert diagnosticar({})[0] == 'SAFETY_BLOCKED'
    base = dict(restauracion=True, regreso_es=True)
    assert diagnosticar(dict(base, motivo='BIOS_FALTANTE'))[0] == 'NEEDS_DEPENDENCY'
    assert diagnosticar(dict(base, motivo='ADAPTADOR'))[0] == 'NEEDS_ADAPTER'
    assert diagnosticar(dict(base, motivo='MANDO_EXTERNO'))[0] == 'NEEDS_CONTROLLER'
