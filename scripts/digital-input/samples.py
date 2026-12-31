"""Contadores numéricos de una muestra PCM16 sin conservar el sonido."""
import struct

def pcm_level(buf):
    values=struct.iter_unpack('<h',buf[:len(buf)//2*2])
    count=peak=audible=0
    for value, in values:
        count+=1
        peak=max(peak,abs(value))
        audible+=abs(value)>=16
    return dict(muestras=count,pico=peak,con_senal=audible)
