"""Planifica la misma cola del coordinador con catálogo vivo y pruebas históricas."""
from collections import Counter, defaultdict, deque
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import urllib.request

SPECIAL = re.compile(
    r'\b(?:zapper|light.?gun|scope|justifier|mouse|paddle|trackball|mahjong|pachinko|'
    r'car(?:ta|d)s|solitario|casino|piano|boktai|tilt|twisted|topsy.?turvy|korokoro|'
    r'prototype|proto|demo|beta|test rom|bios|unlicensed|pirate)\b', re.I)
SPECIAL_META = {'LIGHTGUN', 'SPECIAL_CONTROL', 'ANALOG', 'EXTERNAL_CONTROLLER'}
VARIANT = re.compile(r'\s*(?:\([^()]+\)|\[[^\[\]]+\])\s*$')
TX = re.compile(r'[0-9]{8}T[0-9]{6}_[a-f0-9]{10}')
CORE_POLICY = {
    'gba': ('mgba', (1,), 'mGBA', ('.gba',)),
    'nes': ('fceumm', (1,), 'FCEUmm', ('.nes',)),
    'snes': ('snes9x', (1, 257), 'Snes9x', ('.sfc', '.smc')),
    'gb': ('gambatte', (1,), 'Gambatte', ('.gb',)),
    'gbc': ('gambatte', (1,), 'Gambatte', ('.gbc',)),
    'megadrive': ('genesisplusgx', (1, 513), 'Genesis Plus GX', ('.md', '.gen', '.bin')),
    'mastersystem': ('genesisplusgx', (1, 769), 'Genesis Plus GX', ('.sms',)),
    'fds': ('fceumm', (1,), 'FCEUmm', ('.fds',)),
}


def entries(endpoint, system):
    with urllib.request.urlopen(f'{endpoint}/systems/{system}/games', timeout=8) as stream:
        payload = stream.read(25 * 1024**2)
    data = json.loads(payload)
    if not isinstance(data, list):
        raise RuntimeError('CATALOGO')
    return data


def identity(system, path):
    return hashlib.sha256(f'{system}\n{path}'.encode()).hexdigest()[:15]


def family(entry):
    label = entry.get('name') or Path(entry['path']).stem
    while (shorter := VARIANT.sub('', label)) != label:
        label = shorter
    return ' '.join(re.findall(r'\w+', label.casefold()))


def good_language(path):
    return bool(re.search(r'\b(?:USA|Europe|World|Spain|En|Es|U|E)\b',path))


def ranking(row, existing):
    path = row['path']
    return (row.get('favorite') != 'true', path in existing, not good_language(path),
            not str(row.get('playcount', '0')).strip('0'), path.casefold())


def previous_control(audit, record, profile, live):
    tx = record.get('transaction_id') or ''
    if not TX.fullmatch(tx):
        return None
    path = audit/'runtime'/tx/'manifest.json'
    try:
        info = path.stat()
        if path.resolve(strict=True)!=path or info.st_uid or info.st_mode&0o022 or info.st_size>1024**2:
            return None
        content = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    if content.get('status') != 'RESTORE_VERIFIED' or content.get('transaction_id') != tx:
        return None
    before = next((r.get('before',{}) for r in content.get('entries',[]) if r.get('path')==str(profile)),{})
    old = before.get('sha256')
    if not old or old==live:
        return None
    return old


def discover(api, systems, audit, db_path, original, policy, profile, profile_sha, limit, used_content):
    past = {}
    for row in original['results']:
        past[(row['system'],row['rom'])] = row
    with (audit/'full_game_certification.csv').open(newline='',encoding='utf-8-sig') as stream:
        certification = {(r['system'],r['rom']):r for r in csv.DictReader(stream)}
    stored = {}
    if db_path.is_file():
        with sqlite3.connect(db_path.as_uri()+'?mode=ro',uri=True,timeout=2) as db:
            stored = dict(db.execute('SELECT id,state FROM jobs'))
    exclusions = set(policy['excluidos'])
    reserved = set(policy['pendientes70'])
    statuses, eligible = Counter(), {}
    for system, (core, _, _, suffixes) in CORE_POLICY.items():
        active = systems.get(system,{})
        if (active.get('configured_emulator'),active.get('configured_core'),
                active.get('adapter'),active.get('adapter_status')) != ('libretro',core,'RETROARCH_GENERIC','READY'):
            statuses[system,'ADAPTADOR_O_CORE'] += 1
            continue
        library = entries(api,system)
        paths = Counter(r.get('path') for r in library)
        variants = defaultdict(list)
        for row in library:
            path = row.get('path')
            if (not isinstance(path,str) or paths[path]!=1 or row.get('systemName')!=system
                    or row.get('hidden')!='false' or identity(system,path) in exclusions):
                statuses[system,'OCULTO_EXCLUIDO_O_IDENTIDAD'] += 1
                continue
            if (SPECIAL.search(f"{row.get('name','')} {Path(path).name} {row.get('genre','')}")
                    or Path(path).suffix.lower() not in suffixes):
                statuses[system,'CONTROL_ESPECIAL_O_FORMATO'] += 1
                continue
            key=family(row)
            if key:
                variants[key].append(row)
        candidates = []
        for versions in variants.values():
            versions.sort(key=lambda row:ranking(row,{}))
            row = versions[0]
            statuses[system,'VERSION_ALTERNATIVA'] += len(versions)-1
            path = row['path']
            game_id = identity(system,path)
            if f'{system}:{path}' in reserved:
                statuses[system,'RESERVADO_POR_OTRO_CURSOR'] += 1
                continue
            if stored.get(game_id,'READY') not in ('READY','INTERRUPTED'):
                statuses[system,stored[game_id]] += 1
                continue
            old = past.get((system,path))
            tag = certification.get((system,path),{})
            if (tag.get('recommended_control') in SPECIAL_META or tag.get('control_mode') in SPECIAL_META
                    or tag.get('auto_certification') in ('STATIC_FAIL','GAME_FAIL','ADAPTER_NOT_READY')):
                statuses[system,'REPARACION_O_MANDO_PENDIENTE'] += 1
                continue
            if old and old['result']!='AUTO_PASS':
                statuses[system,'REPARACION_PENDIENTE'] += 1
                continue
            preceding = previous_control(audit,old,profile,profile_sha) if old else None
            if old and not preceding:
                statuses[system,'HISTORICO_VIGENTE_O_SIN_PRUEBA_DE_CAMBIO'] += 1
                continue
            if not old and tag.get('auto_certification') not in (None,'NOT_TESTED'):
                statuses[system,'HISTORIAL_NO_RECONCILIADO'] += 1
                continue
            result = dict(row, job=game_id, core=core, kind='RECERTIFICACION' if old else 'NUEVO',
                          transaction=old.get('transaction_id') if old else None, previous_profile=preceding)
            candidates.append(result)
        candidates.sort(key=lambda row: (row['kind']!='NUEVO',ranking(row,{})))
        statuses[system,'ELEGIBLE_PRELIMINAR'] += len(candidates)
        if candidates:
            eligible[system] = deque(candidates)
    results=[]
    seen = set(used_content)
    order = deque(eligible)
    # Rotar sistemas, también cuando un título individual no pasa después el preflight.
    while order and len(results)<limit:
        system=order.popleft()
        row=eligible[system].popleft()
        checksum=row.get('md5') or None
        if not checksum or checksum.lower() not in seen:
            results.append(row)
            if checksum:
                seen.add(checksum.lower())
        else:
            statuses[system,'CONTENIDO_DUPLICADO'] += 1
        if eligible[system]:
            order.append(system)
    return results,{f'{system}.{code}':total for (system,code),total in sorted(statuses.items()) if total}

