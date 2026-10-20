"""Complete approved coat/shield layers after the verified base finishes.

No game writes or automatic installation. One hidden native worker, immutable
inputs, RAM/disk reserves, explicit partial preservation and complete receipts.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

O = Path(__file__).resolve().parent
R = O.parents[3]
S = O.parent / 'r164'
W = O / '_work'
sys.path.insert(0, str(O.parent / 'r165'))
import run_bank as driver
driver.W = W


def ready_manifest(family, key, action):
    layer = 'lower' if family == 'coat' else 'upper'
    folder = W / 'atlas' / family / key / action / layer
    path = folder / 'manifest.json'
    if not path.exists():
        return None
    m = json.loads(path.read_bytes())
    row = next(r for r in json.loads((O / 'plan.json').read_bytes())['actions'] if r['id'] == action)
    assert m['complete'] and m['frame_count'] == row['samples'] * 8
    assert m['family'] == family and m['variant'] == key and m['action'] == action
    assert m['recipe_sha256'] == driver.sha(O / 'finish_pack.py') and m['changed_rgb_pixels'] > 0
    assert m['frames_tsv_sha256'] == driver.sha(folder / 'frames.tsv') == driver.sha(S / '_work/atlas' / action / layer / 'frames.tsv')
    for page in m['pages']:
        assert driver.sha(folder / page['file']) == page['sha256']
        assert driver.sha(folder / page['mask']) == page['mask_sha256']
    return m


def wait_capacity(state, deadline):
    stable = None
    floor = json.loads((O / 'plan.json').read_bytes())['launch_free_memory_bytes']
    while True:
        now = time.monotonic()
        if now > deadline:
            raise RuntimeError('Capacity deadline reached; complete receipts and partial evidence preserved')
        memory = driver.free_memory()
        stable = (stable or now) if memory >= floor else None
        elapsed = now - stable if stable is not None else 0
        driver.update(state, state='waiting-for-capacity', available_memory_bytes=memory,
                      required_available_memory_bytes=floor,
                      consecutive_capacity_seconds=round(elapsed, 1), child_pid=None)
        if elapsed >= 30:
            return
        time.sleep(5)


def preserve_capacity_partial(family, key, action, state, attempt):
    last = state['processes'][-1]
    assert state.get('child_pid') is None and (last.get('stop_reason') or '').startswith('CAPACITY STOP:')
    target = (W / 'capacity_stops' / f'{family}_{key}_{action}_{attempt}').resolve()
    assert target.is_relative_to((W / 'capacity_stops').resolve())
    target.mkdir(parents=True, exist_ok=False)
    records = {}
    for category in ['raw', 'finished', 'atlas']:
        folder = (W / category / family / key / action).resolve()
        assert folder.is_relative_to((W / category).resolve())
        if not folder.exists():
            continue
        records[category] = {p.relative_to(folder).as_posix(): driver.sha(p) for p in folder.rglob('*') if p.is_file()}
        folder.rename(target / category)
    shutil.copyfile(R / last['log'], target / 'native-log.txt')
    driver.save(target / 'receipt.json', dict(actual_stop=last, preserved_files=records, installed=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', required=True, type=Path)
    a = parser.parse_args()
    plan = json.loads((O / 'plan.json').read_bytes())
    W.mkdir(exist_ok=True)
    (W / 'logs').mkdir(exist_ok=True)
    lock = W / 'worker.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    state = dict(schema='border-rider-r166-variant-progress/1', worker_pid=os.getpid(),
                 started_utc=driver.utc(), completed=[], expected_variant_jobs=319,
                 coat_options=6, shield_options=7, processes=[], installed=False)
    driver.update(state, state='waiting-for-complete-base', child_pid=None)
    deadline = time.monotonic() + 48 * 3600
    try:
        driver.check_frozen(plan)
        base = S / 'layer-audit.json'
        while not base.exists():
            if time.monotonic() > deadline:
                raise RuntimeError('Verified full base is unavailable after48h; no variant render started')
            driver.update(state, state='waiting-for-complete-base', child_pid=None)
            time.sleep(10)
        audit = json.loads(base.read_bytes())
        assert audit['complete_bank'] and audit['complete_actions'] == 29 and audit['upper_pixels_in_lower'] == 0
        assert audit['inputs_sha256'] == driver.sha(S / 'inputs.json') and audit['exporter_sha256'] == driver.sha(S / 'render.py')
        assert shutil.disk_usage(O).free >= plan['minimum_free_disk_bytes'] + plan['storage_peak_gib'] * driver.GiB, 'Complete variant export needs current reserve plus peak output; no cleanup is attempted'
        for row in plan['actions']:
            action = row['id']
            for family, keys in [('coat', plan['coats'][1:]), ('shield', plan['shields'][1:])]:
                for key in keys:
                    label = family + '-' + key + '-' + action
                    if not ready_manifest(family, key, action):
                        for attempt in range(3):
                            try:
                                raw = W / 'raw' / family / key / action / 'frames.json'
                                if not raw.exists():
                                    wait_capacity(state, deadline)
                                    driver.launch([a.blender, '-b', '-t', '2', '--python-exit-code', '13', '--python', O / 'render.py', '--', family, key, action], label + '/raw', state, plan, True)
                                m = json.loads(raw.read_bytes())
                                assert m['complete'] and m['variant_renderer_sha256'] == driver.sha(O / 'render.py') and m['material_adapter_sha256'] == driver.sha(O / 'materials.py')
                                driver.launch([sys.executable, O / 'finish_pack.py', family, key, action], label + '/finish-pack', state, plan)
                                break
                            except AssertionError:
                                if not state['processes'] or not (state['processes'][-1].get('stop_reason') or '').startswith('CAPACITY STOP:') or attempt >= 2:
                                    raise
                                preserve_capacity_partial(family, key, action, state, attempt)
                        assert ready_manifest(family, key, action)
                    state['completed'].append(dict(axis=family, key=key, action=action))
                    driver.update(state, state='variant-layer-complete', stage=label, child_pid=None)
                    print('COMPLETE VARIANT LAYER', len(state['completed']), '/319', label, flush=True)
        driver.check_frozen(plan)
        assert len(state['completed']) == 319
        result = dict(schema='border-rider-r166-variant-export/1', complete=True,
                      checked_utc=driver.utc(), actions=29, coats=plan['coats'], shields=plan['shields'],
                      independent_combinations=42, changed_layer_jobs=319, base_alias_layers=58,
                      all_alpha_and_pivots_exact=True, all_color_and_mask_crops_roundtripped=True,
                      source_approvals=plan['source_approvals'], recipe_hashes=plan['recipe_hashes'],
                      installed=False, visual_review='pending full assembled review; not game acceptance')
        driver.save(O / 'VARIANT_EXPORT_RECEIPT.json', result)
        driver.update(state, state='all-variant-exports-complete-awaiting-review', child_pid=None)
    except BaseException as error:
        driver.update(state, state='stopped-needs-review', error=type(error).__name__ + ': ' + str(error), child_pid=None)
        raise
    finally:
        if lock.exists() and lock.read_text() == str(os.getpid()):
            lock.unlink()


if __name__ == '__main__':
    main()
