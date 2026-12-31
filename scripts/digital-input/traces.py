from collections import deque
from math import isfinite
UMBRAL = 31

class Trazas:
    def __init__(self, bases):
        self.bases = dict(bases)
        self.previos = {key: deque(maxlen=32) for key in bases}
        self.abiertos = {}
        self.cerrados = []
        self.ultimos = {}

    def muestra(self, clave, ns, valor):
        if ns < self.ultimos.get(clave, ns):
            raise RuntimeError('RELOJ')
        self.ultimos[clave] = ns
        previo = self.previos[clave]
        reciente = [ns, valor]
        base = self.bases[clave]
        if abs(valor - base) >= UMBRAL:
            if clave not in self.abiertos:
                self.abiertos[clave] = dict(inicio_ns=ns, pico=valor, n=1, previos=list(previo))
            else:
                pulso = self.abiertos[clave]
                pulso['n'] += 1
                if abs(valor-base) > abs(pulso['pico']-base):
                    pulso['pico'] = valor
        elif clave in self.abiertos:
            pulso = self.abiertos.pop(clave)
            puesto, canal = clave
            self.cerrados.append(dict(pulso, puesto=puesto, canal=canal, fin_ns=ns,
                                      retorno=valor, base=base, duracion_ns=ns-pulso['inicio_ns']))
        previo.append(reciente)

    def pares(self):
        def compatibles(a, b):
            return (a['puesto'] == b['puesto'] and a['pico'] == b['pico']
                    and abs(a['inicio_ns']-b['inicio_ns']) <= 12_000_000
                    and abs(a['fin_ns']-b['fin_ns']) <= 12_000_000)
        hid = [p for p in self.cerrados if p['canal']=='hid']
        ev = [p for p in self.cerrados if p['canal']=='evdev']
        salida = []
        for a in hid:
            candidatos = [b for b in ev if compatibles(a,b)]
            if len(candidatos)==1 and sum(compatibles(c,candidatos[0]) for c in hid)==1:
                b = candidatos[0]
                salida.append(dict(puesto=a['puesto'], valor=a['pico'], hid_ns=a['inicio_ns'],
                                  evdev_ns=b['inicio_ns'], diferencia_ns=a['inicio_ns']-b['inicio_ns'],
                                  hid_duracion_ns=a['duracion_ns'], evdev_duracion_ns=b['duracion_ns'],
                                  hid_retorno=a['retorno'], evdev_retorno=b['retorno']))
        return salida

def marca_evdev(evento):
    if not (0 <= evento.usec < 1_000_000):
        raise RuntimeError('RELOJ')
    return evento.sec*1_000_000_000 + evento.usec*1000
