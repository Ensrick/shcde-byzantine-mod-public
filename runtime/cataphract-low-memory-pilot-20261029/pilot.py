"""Finite native candidate pilot; original source/pose/render math and shadow worker."""
import argparse
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
sys.path.insert(0, str(FROZEN))
sys.path.insert(0, str(HERE))
import bpy
import reference
from export_action import Shadow


class Counters(ctypes.Structure):
    _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
        (name, ctypes.c_size_t) for name in ['peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged',
                                          'nonpaged', 'pagefile', 'peak_pagefile', 'private']]


def memory():
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    api = ctypes.windll.psapi
    api.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    value = Counters()
    value.cb = ctypes.sizeof(value)
    assert value.cb == 80 and api.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(value), value.cb)
    return {name: getattr(value, name) for name in ['ws', 'peak_ws', 'private', 'peak_pagefile']}


class Recorder:
    def __init__(self, evidence):
        self.evidence = evidence
        self.start = time.monotonic()
        self.stages = []

    def record(self, stage, capture=None):
        row = {'stage': stage, 'seconds': time.monotonic() - self.start, **memory(),
               'objects': len(bpy.data.objects), 'meshes': len(bpy.data.meshes),
               'materials': len(bpy.data.materials), 'loaded_images': sum(bool(v.has_data) for v in bpy.data.images)}
        if capture is not None:
            row['candidate'] = capture.diagnostics()
        self.stages.append(row)
        (self.evidence / 'stages.json').write_text(json.dumps(self.stages, indent=2) + '\n', encoding='utf-8')
        print('## LOW MEMORY ' + stage + ' ' + json.dumps({k: row[k] for k in ['seconds', 'ws', 'private', 'peak_ws']}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=list(reference.SCENARIOS), required=True)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--bank', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--evidence', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output, evidence, bank = Path(args.out).resolve(), Path(args.evidence).resolve(), Path(args.bank).resolve()
    assert output.is_relative_to(Path('C:/CodexArtReviews').resolve())
    assert evidence.is_relative_to(ROOT / '_work/cataphract-full-variants-20261028/low_memory_pilot_20261029')
    output.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    recipe = reference.read(bank / args.action / 'recipe.json')
    reference.frozen_sources(recipe)
    executed = []
    for name in ['capture.py', 'policy.py', 'pilot.py', 'reference.py']:
        path = HERE / name
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.source_ref + ':' + path.relative_to(ROOT).as_posix()])
        assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted pilot source: ' + name
        executed.append(reference.pin(path))
    module = importlib.util.spec_from_file_location('cat_low_memory_native_capture', HERE / 'capture.py')
    candidate = importlib.util.module_from_spec(module)
    module.loader.exec_module(candidate)
    recorder = Recorder(evidence)
    recorder.record('factory')
    item = next(v for v in reference.read(FROZEN / 'inputs.json')['actions'] if v['action'] == args.action)
    extra, shadows = {}, {}
    for style in ['lamellar', 'scale']:
        for shape, shield in [('almond_kite', 'almond_kite/chevrons_white'), ('sentinel_round', None), ('long_kite', 'long_kite/chevrons_white')]:
            key = 'shadow_' + style + '_' + shape
            if shield:
                extra[key] = {'style': style, 'shield': shield}
            shadows[key] = key if shield else 'core_' + style + '_steel'
    capture = candidate.LowMemoryCapture(item, evidence / 'temporary', extra=extra, mask_mode='native')
    recorder.record('constructed', capture)
    keys = [key for key in capture.cases if not key.startswith('shadow_')]
    assert len(keys) == 74
    groups = [keys[:14], keys[14:44], keys[44:]]
    worker = Shadow(evidence)
    rows, timings = [], []

    def packet(phase, face, key, value):
        name = args.action + f'_p{phase}_f{face}_' + key + ('.csh' if value[:4] == b'CSH1' else '.cly')
        with (output / name).open('xb') as stream:
            stream.write(value)
        rows.append({'action': args.action, 'phase': phase, 'face': face, 'part': key, 'file': name,
                     'bytes': len(value), 'sha256': hashlib.sha256(value).hexdigest()})

    try:
        for phase in reference.SCENARIOS[args.action]:
            began = time.monotonic()
            capture.snapshot(item['frames'][phase])
            recorder.record('snapshot_' + str(phase), capture)
            for index, group in enumerate(groups):
                capture.prepare_group(group)
                recorder.record(f'phase_{phase}_group_{index}_prepared', capture)
                for face in range(8):
                    rendered = capture.batch(group, face)
                    for key, (value, _, _) in rendered.items():
                        packet(phase, face, key, value)
                    rendered.clear()
                    capture.rows.clear()
                    recorder.record(f'phase_{phase}_group_{index}_face_{face}', capture)
                capture.release_group()
            for face in range(8):
                for key, native in shadows.items():
                    packet(phase, face, key, worker.packet(capture, native, face))
            timings.append({'phase': phase, 'seconds': time.monotonic() - began})
            recorder.record('phase_' + str(phase) + '_complete', capture)
        guard = capture.verify()
        recorder.record('source_guard_passed', capture)
    finally:
        worker.close()
    count = len(reference.SCENARIOS[args.action]) * 8 * 80
    assert len(rows) == count and guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged']
    canvas = capture.native_cfg['canvas']
    result = {'schema': 'cat-low-memory-packets/1', 'directory': str(output),
              'scenarios': [{'action': args.action, 'phases': reference.SCENARIOS[args.action], 'width': canvas['width'],
                             'height': canvas['height'], 'groundY': canvas['height'] - canvas['pivot_px'][1]}],
              'packets': rows, 'source_ref': args.source_ref, 'core': reference.CORE,
              'executed': executed, 'source_guard': guard, 'phase_seconds': timings,
              'total_seconds': time.monotonic() - recorder.start, 'stages': recorder.stages,
              'limits': 'Finite three-phase/two-action/all-eight-facing comparison; full export and game acceptance separate.'}
    reference.save(evidence / 'manifest.json', result)
    print('## LOW MEMORY PILOT CLOSED ' + json.dumps({'action': args.action, 'packets': count,
          'seconds': result['total_seconds'], 'manifest': reference.pin(evidence / 'manifest.json')}), flush=True)


if __name__ == '__main__':
    main()
