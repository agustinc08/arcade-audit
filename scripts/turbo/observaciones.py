"""Atribución de nodos PipeWire y criterio de extensión de tanda.

El integrador debe controlar la identidad del proceso, su ventana, el volumen y la
ruta antes y después de adquirir cada intervalo. Nunca sumar los dos nodos de una
misma observación como si fueran dos intervalos. Esta función no captura audio.
"""
def attribution(graph):
    nodes = {entry['id']:entry['info'] for entry in graph if entry.get('type')=='PipeWire:Interface:Node'}
    clients = {entry['id']:entry['info'].get('props',{}) for entry in graph
               if entry.get('type')=='PipeWire:Interface:Client'}
    links = {(entry['info']['output-node-id'],entry['info']['input-node-id']) for entry in graph
             if entry.get('type')=='PipeWire:Interface:Link' and entry['info']['state']=='active'}
    return nodes,clients,links


def owned(props, clients, pid):
    direct = props.get('application.process.id')
    local = clients.get(props.get('client.id'),{}).get('application.process.id')
    pids = {str(id) for id in (direct,local) if id is not None}
    return pids=={str(pid)}


def verified_route(graph, pid, sink_name, dual=False):
    nodes, clients, links = attribution(graph)
    sinks = [node for node,info in nodes.items()
             if info['props'].get('node.name')==sink_name
             and info['props'].get('media.class')=='Audio/Sink' and info['state']=='running']
    if len(sinks)!=1:
        return None
    sink,=sinks
    identified = [output for output,destination in links if destination==sink and output in nodes
                  and nodes[output]['state']=='running'
                  and nodes[output]['props'].get('media.class')=='Stream/Output/Audio'
                  and owned(nodes[output]['props'],clients,pid)]
    if dual:
        if len(identified) != 2:
            return None
        serials = [nodes[node]['props'].get('object.serial') for node in identified]
        if any(type(sn) is not int or sn <= 0 for sn in serials) or len(set(serials))!=2:
            return None
        # Dos salidas de la misma instancia mGBA. Separar los dos seriales.
        # El monitor se liga a su serial único y nunca al mix de HDMI.
        output = identified[serials.index(min(serials) if dual=='anterior' else max(serials))]
    else:
        if len(identified)!=1:
            return None
        output,=identified
    serial = nodes[output]['props'].get('object.serial')
    return (sink,output,serial) if type(serial) is int and serial>0 else None


def verified_monitor(graph, source, recorder_pid):
    nodes, clients, links = attribution(graph)
    sinks = [node for node,info in nodes.items()
             if info['props'].get('media.class')=='Stream/Input/Audio'
             and owned(info['props'],clients,recorder_pid) and info['state']=='running']
    return len(sinks)==1 and {sender for sender,receiver in links if receiver==sinks[0]}=={source}


def motivo_av(result):
    frames = {row.get('frame_sha256') for row in result['imagen'] if row.get('status') == 'VISUAL_ACTIVITY'}
    sounds = sum(row['con_senal'] >= 25 for row in result['audio'])
    if len(frames) >= 2 and sounds >= 2:
        return 'RUTA_HDMI_NO_CONFIRMADA'
    if not result['audio']:
        return 'AUDIO_SIN_CAPTURA'
    if sounds < 2 and len(frames) < 2:
        return 'IMAGEN_Y_AUDIO_INSUFICIENTES'
    if sounds < 2:
        return 'AUDIO_INSUFICIENTE'
    return 'IMAGEN_SIN_VARIACION'


def escala_siguiente(escala, total, aprobados):
    assert escala in (10, 25, 50, 100) and 0 <= aprobados <= total <= escala
    if total < escala or aprobados * 10 < total * 9:
        return escala
    return {10: 25, 25: 50, 50: 100, 100: 100}[escala]

if __name__ == '__main__':
    assert escala_siguiente(10, 10, 8) == 10
    assert escala_siguiente(10, 10, 9) == 25
    assert escala_siguiente(25, 23, 23) == 25
    assert escala_siguiente(25, 25, 23) == 50
    assert escala_siguiente(50, 50, 45) == 100
    assert escala_siguiente(100, 100, 100) == 100
    assert not owned({'application.process.id': 3, 'client.id': 8}, {8: {'application.process.id': 4}}, 3)
