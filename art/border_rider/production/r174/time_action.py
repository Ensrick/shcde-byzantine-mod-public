"""Time and verify one action in Blender across its complete appearance set."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic

from pack_layer import BASE, HERE, verify_and_pack

sys.path.insert(0, str(HERE.parent/'r173'))
from action_ready import verify
sys.path.insert(0, str(HERE.parent/'r171'))
from coat_finish import build_shadow_archive


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def record(path, data):
    pending = path.with_suffix('.tmp')
    pending.write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
    pending.replace(path)


def valid_packed(folder, reference=None):
    receipt = load(folder/'TIMING.json')
    if reference is not None and receipt['frames_tsv_sha256']!=reference:
        raise ValueError('Appearance atlas changed frame layout or pivots')
    if digest(folder/'frames.tsv')!=receipt['frames_tsv_sha256']:
        raise ValueError('Changed packed frame table')
    for page in receipt['pages']:
        if digest(folder/page['file'])!=page['sha256'] or digest(folder/page['mask'])!=page['mask_sha256']:
            raise ValueError('Changed appearance atlas page')
    return receipt


def time_action(action, sequence, suffix, wait_seconds, only=None):
    catalogue = load(BASE/'inputs.json')
    spec = next(row for row in catalogue['actions'] if row['id']==action)
    prerequisites = verify(spec)
    if only is not None and (only[0] not in ('coat','shield') or only[1] not in prerequisites['appearances'][only[0]+'s']):
        raise ValueError('Unknown approved appearance')
    work = HERE/'_work'
    work.mkdir(exist_ok=True)
    runs = HERE.parent/'r172/_work'
    supervisor = HERE.parent/'r172/run_probe.py'
    report = work/f'{sequence}-action.json'
    lock = work/f'{sequence}.lock'
    with lock.open('x',encoding='utf8') as stream:
        stream.write(str(os.getpid()))
    state = dict(schema='border-rider-timed-action/1', action=action, complete=False, installed=False,
                 state='starting', prerequisites=prerequisites, layers=[])
    started = monotonic()
    try:
        shadow = work/f'{sequence}-shadow.zip'
        shadow_metadata = work/f'{sequence}-shadow.json'
        if not shadow_metadata.exists():
            existing = HERE.parent/'r171/_work'/f'{action}-shadow.zip'
            candidate = HERE.parent/'r171/_work/shadow_archive.json'
            registered = load(candidate) if existing.is_file() and candidate.is_file() else None
            if registered and registered['raw_receipt_sha256']==prerequisites['inputs'][f'_work/raw/{action}'] and digest(existing)==registered['sha256']:
                record(shadow_metadata,dict(registered,reused_from_existing=True))
                shadow = existing
            else:
                begin = monotonic()
                raw = BASE/'_work/raw'/action
                shadow_info = build_shadow_archive(shadow,raw,(raw/'frames.json').read_bytes(),catalogue['config']['shadow'])
                shadow_info.pop('keys')
                record(shadow_metadata,dict(shadow_info,seconds=monotonic()-begin,reused_from_existing=False))
        state['shadow'] = load(shadow_metadata)
        if state['shadow'].get('reused_from_existing'):
            shadow = HERE.parent/'r171/_work'/f'{action}-shadow.zip'
        if digest(shadow)!=state['shadow']['sha256']:
            raise ValueError('Shared shadow archive changed')
        for axis in ('coat','shield'):
            reference = None
            for appearance in prerequisites['appearances'][axis+'s']:
                if only is not None and (axis,appearance) != tuple(only):
                    continue
                name = f'{sequence}-{axis}-{appearance}'.lower().replace('_','-')
                output = work/name
                if not (output/'TIMING.json').is_file():
                    run = next((folder for folder in sorted(runs.glob(name+'*'))
                                if (folder.name==name or folder.name.startswith(name+'-retry')) and (folder/'pixels/PROBE.json').exists()
                                and (folder/'RUN.json').exists() and load(folder/'RUN.json').get('worker_exit')==0), None)
                    if run is None:
                        run_name = name if not (runs/name).exists() else f'{name}-{suffix}'
                        state.update(state='rendering', active_layer=[axis,appearance], active_run=run_name)
                        record(report,state)
                        result = subprocess.run([sys.executable,'-B',str(supervisor),'--run',run_name,
                                                 '--wait-seconds',str(wait_seconds),'--layer',action,axis,appearance],
                                                cwd=BASE.parents[3],timeout=wait_seconds+700)
                        if result.returncode!=0:
                            failed = runs/run_name/'RUN.json'
                            reason = load(failed).get('error','unknown') if failed.is_file() else 'runner stopped before receipt'
                            raise RuntimeError(f'{axis} {appearance}: {reason}')
                        run = runs/run_name
                    state.update(state='packing',active_layer=[axis,appearance], active_run=run.name)
                    record(report,state)
                    verify_and_pack(run,output,shadow)
                layer = valid_packed(output,reference)
                reference = layer['frames_tsv_sha256']
                if (layer['action'],layer['axis'],layer['key'])!=(action,axis,appearance):
                    raise ValueError('Packed output belongs to a different appearance')
                state['layers'].append(layer)
                state.update(state='layer-verified',active_layer=None,active_run=None)
                record(report,state)
                print(f"Verified {axis} {appearance}: {layer['renderer_wall_seconds']:.2f}s renderer, "
                      f"{layer['verify_pack_seconds']:.2f}s packing",flush=True)
        state.update(complete=len(state['layers'])==13,state='verified',
                     session_seconds=monotonic()-started,
                     renderer_seconds=sum(row['renderer_wall_seconds'] for row in state['layers']),
                     packing_seconds=sum(row['verify_pack_seconds'] for row in state['layers']))
    except BaseException as error:
        state.update(state='stopped',error=f'{type(error).__name__}: {error}',session_seconds=monotonic()-started)
        raise
    finally:
        record(report,state)
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action')
    parser.add_argument('--sequence', required=True)
    parser.add_argument('--retry', default='retry1')
    parser.add_argument('--wait-seconds', type=int, choices=(0,120,300,600),default=120)
    parser.add_argument('--only', nargs=2, metavar=('AXIS','APPEARANCE'))
    args = parser.parse_args()
    if not all(re.fullmatch(r'[a-z0-9-]+',name) for name in (args.sequence,args.retry)):
        parser.error('Use lowercase letters, digits and hyphens in run names')
    time_action(args.action,args.sequence,args.retry,args.wait_seconds,args.only)


if __name__=='__main__':
    main()
