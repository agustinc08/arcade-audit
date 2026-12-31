"""Métricas de sesión. El panel recibe tasas en décimas por hora y ETA en segundos.
Las aprobaciones y reparaciones son subconjuntos de las ejecuciones.
La vista suspende la ETA durante un bloqueo y mientras no haya una muestra suficiente.
"""
def ritmo(n,seg):
 return round(n*36000/seg) if n is not None and seg>=5 else None


def estimacion(pendientes,ejecutados,segundos):
 # El denominador es el tiempo real de la sesión con las esperas y el reposo.
 if ejecutados<3 or segundos<5 or pendientes<1:return None
 valor=round(pendientes*segundos/ejecutados)
 return valor if 1<=valor<=31536000 else None

if __name__ == '__main__':
    assert estimacion(73, 2, 1000) is None
    assert estimacion(73, 20, 3600) == 13140
    assert ritmo(10, 3600) == 100
    assert ritmo(0, 1) is None
