#!/usr/bin/env python3
"""Version 1 contributor contract for module JSON; never executes driver code."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-((?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$")
TRANSPORTS = {'WEBSOCKET','WS','WSS','TCP','TCP_STREAM','UDP','UDP_SESSION','CUSTOM','HTTP','HTTPS','OSC','MIDI','SSH'}
FIELD_TYPES = {'text','number','num','int','double','float','dropdown','select','choice','choices','menu','toggle','boolean','bool','switch'}

def fields(items, location):
    if not isinstance(items, list):
        raise ValueError(location + ' must be an array')
    seen = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'].strip() or item['id'] in seen:
            raise ValueError(location + ' contains an empty or duplicate ID')
        seen.add(item['id'])
        if not isinstance(item.get('type', 'text'), str) or item.get('type', 'text').lower() not in FIELD_TYPES:
            raise ValueError(location + ' has unsupported field type')
        for key in ('minValue','maxValue','stepValue'):
            if key in item and (isinstance(item[key], bool) or not isinstance(item[key], (int,float))):
                raise ValueError(location + ' has invalid ' + key)
        if 'minValue' in item and 'maxValue' in item and item['minValue'] > item['maxValue']:
            raise ValueError(location + ' has a minimum greater than its maximum')
        if 'stepValue' in item and item['stepValue'] <= 0:
            raise ValueError(location + ' has a nonpositive step')

def check(path, node):
    raw = path.read_bytes()
    if len(raw) > 1_048_576: raise ValueError('module exceeds 1 MiB')
    doc = json.loads(raw)
    if not isinstance(doc, dict): raise ValueError('module must be an object')
    version = doc.get('validationContractVersion', 1)
    if version is None: version = 1
    if type(version) is not int or version != 1: raise ValueError('unsupported validationContractVersion')
    mid = doc.get('id')
    if not isinstance(mid, str) or not re.fullmatch(r'[a-z0-9_-]+', mid) or mid != path.stem: raise ValueError('invalid or mismatched module ID')
    if not isinstance(doc.get('name'), str) or not doc['name'].strip(): raise ValueError('missing module name')
    if not isinstance(doc.get('version'), str) or not SEMVER.fullmatch(doc['version']): raise ValueError('invalid semantic version')
    config = doc.get('connectionConfig') or {}
    if not isinstance(config, dict): raise ValueError('connectionConfig must be an object')
    protocol = config.get('protocol', doc.get('defaultProtocol', doc.get('protocol', 'HTTP')))
    transport = config.get('transport', protocol)
    if not isinstance(transport, str) or transport.upper() not in TRANSPORTS: raise ValueError('unsupported transport')
    fields(config.get('setupFields', []), 'setupFields')
    actions = doc.get('actions')
    if not isinstance(actions, list): raise ValueError('actions must be an array')
    seen = set()
    for action in actions:
        if not isinstance(action, dict) or not isinstance(action.get('id'), str) or not action['id'].strip() or action['id'] in seen: raise ValueError('empty or duplicate action ID')
        seen.add(action['id'])
        fields(action.get('inputs', []), 'inputs for ' + action['id'])
    script = doc.get('driverScript', '')
    if not isinstance(script, str) or len(script.encode('utf-8')) > 524_288: raise ValueError('invalid or oversized driver script')
    if script:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', encoding='utf-8') as temp:
            temp.write(script); temp.flush()
            result = subprocess.run([node, '--check', temp.name], capture_output=True, text=True, timeout=10)
            if result.returncode: raise ValueError('JavaScript syntax error: ' + result.stderr.strip())

def main():
    if len(sys.argv) != 2: print('Usage: module_contract.py <module-directory>', file=sys.stderr); return 2
    node = shutil.which('node')
    if not node: print('node is required for syntax checks', file=sys.stderr); return 2
    paths = sorted(Path(sys.argv[1]).glob('*.json'))
    paths = [p for p in paths if p.name != 'manifest.json']
    if not paths: print('No module JSON files found', file=sys.stderr); return 1
    errors = []
    for path in paths:
        try: check(path, node)
        except (OSError, ValueError, subprocess.TimeoutExpired) as e: errors.append(f'{path.name}: {e}')
    if errors: print('\n'.join(errors), file=sys.stderr); return 1
    print(f'Version 1 contract passed for {len(paths)} modules.')
    return 0

if __name__ == '__main__': sys.exit(main())
