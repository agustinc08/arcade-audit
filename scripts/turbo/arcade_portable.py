"""Reglas portables para preparar una revisión de sets arcade.

Usar Python 3.10 o posterior. Ejecutar este archivo prueba ejemplos sintéticos en memoria.
La entrada es un fragmento de un DAT de confianza y los ZIP del juego y dependencias.
Quien integra el módulo debe comprobar el par core y DAT antes de invocar revisar,
leer la configuración efectiva e inmovilizar los archivos durante la comprobación.
Para catálogos grandes conviene filtrar las máquinas elegidas y su cadena de padres.

MAME admite nombres de merge declarados en el DAT. FBNeo requiere los nombres
propios de cada set. Neo Geo permite discriminar variantes alternativas del BIOS
únicamente con una política explícita que incluya la variante configurada y la base.
Los juegos con discos, dispositivos auxiliares o samples se derivan a otro validador.

El resultado APTO_ESTATICO necesita aún pruebas de mandos, arranque, imagen, audio,
salida, retorno al menú y restauración. Este módulo nunca autoriza un lanzamiento.
"""

from dataclasses import dataclass
from io import BytesIO
import re
import unittest
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import crc32, error as ZlibError


@dataclass(frozen=True)
class Variante:
    conjunto: str
    base: frozenset[str]
    alternativas: frozenset[str]
    elegida: str
    alias: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Decision:
    estado: str
    motivo: str
    cadena: tuple[str, ...]
    autoriza_lanzamiento: bool = False


class Revision(ValueError):
    pass


def exigir(condicion, mensaje):
    if not condicion:
        raise Revision(mensaje)


def inventario(datos: bytes):
    """Lee en memoria todos los miembros. Nunca extrae archivos."""
    exigir(0 < len(datos) <= 96 * 1024**2, 'ZIP_TAMANO')
    with ZipFile(BytesIO(datos)) as archivo:
        miembros = archivo.infolist()
        exigir(0 < len(miembros) <= 1024, 'ZIP_CANTIDAD')
        exigir(sum(m.file_size for m in miembros) <= 192 * 1024**2, 'ZIP_EXPANSION')
        exigir(len({m.filename.casefold() for m in miembros}) == len(miembros), 'ZIP_DUPLICADO')
        for m in miembros:
            exigir(m.filename not in ('', '.', '..') and not re.search(r'[/\\:\0]', m.orig_filename)
                   and 0 < m.file_size and not m.flag_bits & 1 and not m.is_dir()
                   and m.compress_type in (ZIP_STORED, ZIP_DEFLATED), 'ZIP_ESTRUCTURA')
        exigir(archivo.testzip() is None, 'ZIP_CRC')
        return {m.filename: (m.CRC, m.file_size) for m in miembros}


def requeridos(ficha):
    resultado = {}
    for r in ficha.findall('rom'):
        nombre, crc, tam = r.get('name'), r.get('crc', ''), r.get('size', '')
        exigir(nombre and nombre not in resultado and re.fullmatch('[a-fA-F0-9]{8}', crc)
               and re.fullmatch('[1-9][0-9]{0,9}', tam) and r.get('status', 'good') == 'good',
               'DAT_MIEMBRO')
        resultado[nombre] = (int(crc, 16), int(tam))
    exigir(resultado, 'DAT_VACIO')
    return resultado


def verificar_variante(regla, bios, observado, eleccion):
    exigir(regla.base and not regla.base & regla.alternativas
           and regla.base | regla.alternativas == set(bios)
           and eleccion == regla.elegida and eleccion in regla.alternativas, 'BIOS_POLITICA')
    nombres = dict(regla.alias)
    exigir(len(nombres) == len(regla.alias) and set(nombres) <= set(bios)
           and len(set(nombres.values())) == len(nombres)
           and not set(nombres.values()) & set(bios), 'BIOS_ALIAS')
    for nombre, esperado in bios.items():
        vistos = {observado[k] for k in (nombre, nombres.get(nombre)) if k in observado}
        exigir(not vistos or vistos == {esperado}, 'BIOS_INCOMPATIBLE')
        if nombre in regla.base or nombre == eleccion:
            exigir(vistos, 'BIOS_FALTANTE')


def revisar(dat, archivos, titulo, core, *, par_verificado=False, variante=None, eleccion=None):
    cadena = []
    try:
        exigir(par_verificado is True and core in ('mame', 'fbneo'), 'CORE_DAT_SIN_VALIDAR')
        exigir(0 < len(dat) <= 8 * 1024**2, 'DAT_TAMANO')
        indice = {}
        for ficha in ET.fromstring(dat):
            if ficha.tag in ('machine', 'game'):
                clave = ficha.get('name')
                exigir(clave and clave not in indice, 'DAT_IDENTIDAD')
                indice[clave] = ficha
        actual = titulo
        while actual:
            exigir(actual in indice and actual not in cadena and len(cadena) < 8, 'DAT_CADENA')
            ficha = indice[actual]
            exigir(not any(ficha.find(t) is not None for t in ('disk', 'device', 'device_ref', 'sample'))
                   and not ficha.get('sampleof'), 'DEPENDENCIA_ESPECIAL')
            padres = {ficha.get(k) for k in ('cloneof', 'romof') if ficha.get(k)}
            exigir(len(padres) <= 1, 'DAT_RAMIFICADO')
            cadena.append(actual)
            actual = next(iter(padres), None)
        exigir(cadena and indice[titulo].get('runnable', 'yes') == 'yes'
               and indice[titulo].find('driver[@status="good"]') is not None, 'DRIVER')
        exigir(all(k in archivos for k in cadena), 'ZIP_AUSENTE')
        datos = {k: inventario(archivos[k]) for k in cadena}
        if variante:
            exigir(core == 'fbneo' and cadena == [titulo, variante.conjunto], 'BIOS_CADENA')
            bios = requeridos(indice[variante.conjunto])
            verificar_variante(variante, bios, datos[variante.conjunto], eleccion)
            propios = requeridos(indice[titulo])
            exigir(set(propios) - set(bios), 'DAT_SIN_JUEGO')
            exigir(all(propios[n] == bios[n] for n in propios.keys() & bios.keys()), 'BIOS_CONFLICTO')
            incrustados = {k: v for k, v in datos[titulo].items() if k not in propios.keys() - bios.keys()}
            if incrustados:
                verificar_variante(variante, bios, incrustados, eleccion)
        for clave in cadena if core == 'fbneo' else [titulo]:
            if variante and clave == variante.conjunto:
                continue
            tabla = requeridos(indice[clave])
            for rom in indice[clave].findall('rom'):
                nombre = rom.get('name')
                if variante and nombre in bios:
                    continue
                exigir(not rom.get('bios'), 'BIOS_SIN_SELECCION')
                nombres = {nombre}
                if core == 'mame' and rom.get('merge'):
                    nombres.add(rom.get('merge'))
                fuentes = cadena if core == 'mame' else [clave]
                encontrados = {datos[k][n] for k in fuentes for n in nombres if n in datos[k]}
                exigir(encontrados == {tabla[nombre]}, 'MIEMBRO_FALTANTE_O_CONFLICTIVO')
    except Revision as exc:
        return Decision('REVISION', str(exc), tuple(cadena))
    except (BadZipFile, ET.ParseError, OSError, EOFError, ZlibError, NotImplementedError, RuntimeError, ValueError):
        return Decision('REVISION', 'LECTURA_INVALIDA', tuple(cadena))
    return Decision('APTO_ESTATICO', 'CRC_TAMANO_Y_DEPENDENCIAS', tuple(cadena))


def paquete(**fragmentos):
    salida = BytesIO()
    with ZipFile(salida, 'w') as archivo:
        for nombre, datos in fragmentos.items():
            archivo.writestr(nombre, datos)
    return salida.getvalue()


def miembro(nombre, datos, extra=''):
    return f'<rom name="{nombre}" crc="{crc32(datos):08x}" size="{len(datos)}" {extra}/>'


class Ejemplos(unittest.TestCase):
    def setUp(self):
        pieza = miembro('dato', b'prueba')
        self.dat = ('<datafile><game name="juego" romof="base"><driver status="good"/>'
                    + pieza + '</game><game name="base">' + miembro('comun', b'a')
                    + miembro('una', b'b') + miembro('otra', b'c') + '</game></datafile>').encode()
        self.zips = dict(juego=paquete(dato=b'prueba'), base=paquete(comun=b'a', una=b'b'))
        self.regla = Variante('base', frozenset({'comun'}), frozenset({'una', 'otra'}), 'una')

    def evaluar(self, **cambios):
        args = dict(dat=self.dat, archivos=self.zips, titulo='juego', core='fbneo',
                    par_verificado=True, variante=self.regla, eleccion='una')
        resultado = revisar(**(args | cambios))
        self.assertFalse(resultado.autoriza_lanzamiento)
        return resultado.estado

    def test_eleccion(self):
        self.assertEqual(self.evaluar(), 'APTO_ESTATICO')
        for caso in (dict(par_verificado=False), dict(variante=None), dict(eleccion='otra'),
                     dict(archivos={'juego': self.zips['juego']}),
                     dict(archivos=self.zips | {'base': paquete(comun=b'a')}),
                     dict(archivos=self.zips | {'juego': paquete(dato=b'cambio')}),
                     dict(archivos=self.zips | {'juego': self.zips['juego'].replace(b'prueba', b'cambio')}),
                     dict(dat=self.dat.replace(b'<driver', b'<disk/><driver')),
                     dict(dat=self.dat.replace(b'<driver', b'<sample/><driver')),
                     dict(dat=self.dat.replace(b'romof="base"', b'romof="juego"'))):
            with self.subTest(caso=tuple(caso)):
                self.assertEqual(self.evaluar(**caso), 'REVISION')

    def test_merge(self):
        dat = self.dat.replace(b'name="dato"', b'name="dato" merge="padre"')
        archivos = dict(juego=paquete(extra=b'x'), base=paquete(padre=b'prueba'))
        self.assertEqual(self.evaluar(core='mame', variante=None, dat=dat, archivos=archivos), 'APTO_ESTATICO')
        archivos['juego'] = paquete(dato=b'conflicto')
        self.assertEqual(self.evaluar(core='mame', variante=None, dat=dat, archivos=archivos), 'REVISION')


if __name__ == '__main__':
    unittest.main()

