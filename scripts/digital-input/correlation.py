MARGEN_NS = 70_000_000

def exigir(ok,key):
    if not ok:
        raise RuntimeError(key)

def cerrar_pareja(candidatos):
    exigir(set(candidatos)=={'hid','evdev'},'Z_SIN_DOBLE_EVIDENCIA')
    hid,ev=candidatos['hid'],candidatos['evdev']
    exigir(hid['puesto']==ev['puesto'] and hid['puesto'] in ('P2','P4'),'Z_FUERA_DE_PERFIL')
    exigir(hid['pico']==ev['pico'] and hid['n']==ev['n']==1,'Z_AMBIGUO')
    exigir(all(5_000_000<=c['duracion_ns']<=11_000_000 for c in (hid,ev)), 'Z_SOSTENIDO_O_CORTO')
    exigir(abs(hid['inicio_ns']-ev['inicio_ns'])<=3_000_000
           and abs(hid['fin_ns']-ev['fin_ns'])<=3_000_000
           and abs(hid['retorno']-ev['retorno'])<=1,'Z_SIN_CORRELACION')
    return dict(puesto=hid['puesto'],hid=hid,evdev=ev)

class Verificador:
    def __init__(self,traza,emitir):
        self.traza=traza
        self.emitir=emitir
        self.picos=0

    def revisar(self,ns):
        t=self.traza
        grupos={}
        for c in t.cerrados:
            k=c['puesto']
            p=grupos.setdefault(k,{})
            exigir(c['canal'] not in p,'Z_AMBIGUO')
            p[c['canal']]=c
        for puesto,par in grupos.items():
            if len(par)==2:
                c=cerrar_pareja(par)
                exigir(not any(p==puesto for p,_ in t.abiertos),'Z_REPETIDO')
                if ns-max(par['hid']['fin_ns'],par['evdev']['fin_ns'])>=18_000_000:
                    self.emitir(c)
                    self.picos+=1
                    self.traza.cerrados[:]=[x for x in t.cerrados if x['puesto']!=puesto]
        inicios=[x['inicio_ns']for x in t.abiertos.values()]+[x['inicio_ns']for x in t.cerrados]
        exigir(not inicios or ns-min(inicios)<=MARGEN_NS,'Z_SIN_RETORNO_VERIFICADO')
