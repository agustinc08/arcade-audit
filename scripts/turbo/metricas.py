"""Métricas de sesión. El panel recibe tasas en décimas por hora y ETA en segundos.
Las aprobaciones y reparaciones son subconjuntos de las ejecuciones.
La vista suspende la ETA durante un bloqueo y mientras no haya una muestra suficiente.
"""
def ritmo(n,seg):
 return round(n*36000/seg) if n is not None and seg>=5 else None


def estimacion(pendientes,intervalos,arranque_actual,ahora):
 # Cada intervalo abarca desde la reserva hasta el registro posterior a la restauración.
 if pendientes<1 or len(intervalos)<3 or type(arranque_actual)!=int:return None
 total=anterior=0
 for inicio,fin in intervalos:
  if type(inicio)!=int or type(fin)!=int or not anterior<=inicio<fin:return None
  total+=fin-inicio
  anterior=fin
 if not anterior<=arranque_actual<=ahora:return None
 media=total/len(intervalos)
 restante=max(0,media-(ahora-arranque_actual))
 valor=round((pendientes-1)*media+restante)
 return valor if 1<=valor<=31536000 else None

if __name__ == '__main__':
    muestra=[(10,30),(30,60),(61,83),(84,104)]
    assert estimacion(180, muestra, 105, 114)==4131
    assert estimacion(1, muestra, 105, 140) is None
    assert estimacion(50, muestra[:2], 105, 114) is None
    assert estimacion(50, muestra, 101, 114) is None
    assert ritmo(10,3600)==100
