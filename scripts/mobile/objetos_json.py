"""Analizador estricto de objetos JSON para una interfaz de control. Los límites de tamaño se aplican al recibir el mensaje."""
import json

def mobile_parse(raw):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('Campos duplicados')
        return result
    obj = json.loads(raw, object_pairs_hook=unique)
    if type(obj) is not dict:
        raise ValueError('Formato')
    return obj

if __name__=='__main__':
    assert mobile_parse(b'{"op":"estado"}')=={'op':'estado'}
    for case in (b'{"op":"estado","op":"otro"}', b'[]', b'null'):
        try:
            mobile_parse(case)
        except ValueError:
            pass
        else:
            raise AssertionError('Aceptó un mensaje ambiguo')
