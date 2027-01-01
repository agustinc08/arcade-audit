"""Registro de dos canales en orden de llegada. Uso con un productor y un consumidor.
El monitor de actividad debe interrumpir el trabajo ante fallo o saturación.
El hilo de control hace los checkpoints y verifica el estado antes de dar un resultado.
El propietario conserva los archivos abiertos hasta el cierre del escritor.
"""
import os
import queue
import threading
import time

def require(ok,code):
    if not ok:
        raise RuntimeError(code)

class RegistroDiferido:
    """Un escritor por sesión. La vigilancia no hace E/S de archivos regulares."""
    def __init__(self,streams,capacity=4096):
        self.streams=streams
        self.pending=queue.Queue(maxsize=capacity)
        self.failed=threading.Event()
        self.finished=threading.Event()
        self.max_write_ns=0
        self.high_water=0
        self.writer=threading.Thread(target=self.consume,name='registro_hid',daemon=True)
        self.writer.start()

    def consume(self):
        try:
            while True:
                item=self.pending.get()
                if item is None:
                    break
                target,data=item
                start=time.monotonic_ns()
                if target is None:
                    for stream in self.streams:
                        stream.flush()
                        os.fsync(stream.fileno())
                    data.set()
                else:
                    require(self.streams[target].write(data)==len(data),'ESCRITURA_INCOMPLETA')
                self.max_write_ns=max(self.max_write_ns,time.monotonic_ns()-start)
        except BaseException:
            self.failed.set()
        finally:
            self.finished.set()

    def append(self,target,data):
        if self.failed.is_set() or not self.writer.is_alive():
            raise RuntimeError('REGISTRO_HID')
        try:
            self.pending.put_nowait((target,data))
            self.high_water=max(self.high_water,self.pending.qsize())
        except queue.Full as error:
            self.failed.set()
            raise RuntimeError('REGISTRO_HID') from error

    def checkpoint(self):
        # Nunca desde el hilo del monitor. El orden FIFO asegura ambos registros.
        done=threading.Event()
        self.append(None,done)
        require(done.wait(5) and not self.failed.is_set(),'REGISTRO_HID')

    def close(self):
        try:
            self.pending.put(None,timeout=1)
        except queue.Full:
            self.failed.set()
        self.writer.join(timeout=5)
        require(not self.writer.is_alive() and not self.failed.is_set(),'REGISTRO_HID')

if __name__ == '__main__':
    from tempfile import TemporaryFile
    with TemporaryFile() as a, TemporaryFile() as b:
        registro=RegistroDiferido((a,b))
        try:
            registro.append(0,b'a')
            registro.append(1,b'b')
            registro.append(0,b'c')
            registro.checkpoint()
        finally:
            registro.close()
        a.seek(0)
        b.seek(0)
        assert a.read()==b'ac' and b.read()==b'b'
