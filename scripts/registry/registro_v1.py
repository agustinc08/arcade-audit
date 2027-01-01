"""Contrato de registro v1. Para muestras sintéticas y arqueo de formato.
El planificador instalado valida además el medio, catálogo, dependencias y restauración.
"""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROM = Path("catalogo-de-ejemplo")

@dataclass(frozen=True)
class Candidate:
    system: str
    emulator: str
    core: str
    filename: str
    sha256: str
    info: str
    caption: str
    devices: frozenset[int]
    bios: tuple
    pilot: str

    @property
    def rom(self):
        return ROM/self.system/self.filename

    @property
    def key(self):
        return hashlib.sha256(f'{self.system}\n{self.rom}'.encode()).hexdigest()[:15]

def parse(raw):
    spec=json.loads(raw)
    if set(spec)!= {'version','candidatos'} or spec['version']!=1:
        raise ValueError('VERSION_ADAPTADORES')
    candidates=[]
    for row in spec['candidatos']:
        c=Candidate(**dict(row,devices=frozenset(row['devices']),bios=tuple(tuple(x) for x in row['bios'])))
        if (not re.fullmatch('[a-z0-9_]+',c.system) or not re.fullmatch('[a-z0-9_-]+',c.core)
            or c.emulator not in ('libretro','ppsspp') or Path(c.filename).name!=c.filename
            or not re.fullmatch('[a-f0-9]{64}',c.sha256) or c.pilot not in ('DIGITAL','PSP_SIN_ENTRADA')
            or not c.devices or not c.devices<=frozenset((1,513,257))):
            raise ValueError('DECLARACION_ADAPTADOR')
        if any(Path(n).name!=n or not re.fullmatch('[a-f0-9]{32}',h) for n,h in c.bios):
            raise ValueError('BIOS_ADAPTADOR')
        candidates.append(c)
    if len(candidates)!=len({c.key for c in candidates}):
        raise ValueError('ADAPTADOR_DUPLICADO')
    return tuple(candidates)
if __name__=='__main__':
    demo=dict(system='ejemplo',emulator='libretro',core='core_demo',
              filename='cartucho.prueba',sha256='a'*64,info='core_demo.info',
              caption='Core para prueba',devices=[1],bios=[],pilot='DIGITAL')
    assert len(parse(json.dumps(dict(version=1,candidatos=[demo]))))==1
    for bad in (dict(version=2,candidatos=[demo]),
                dict(version=1,candidatos=[demo,demo]),
                dict(version=1,candidatos=[dict(demo,filename='../medio')]),
                dict(version=1,candidatos=[dict(demo,devices=[0])])):
        try:parse(json.dumps(bad))
        except ValueError:pass
        else:raise AssertionError("Se aceptó una declaración no válida")
