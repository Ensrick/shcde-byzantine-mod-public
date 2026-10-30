"""Finite cache-only candidate; original frozen phase/face/group render order."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
REVIEW = Path('C:/CodexArtReviews/byzantine-cataphract-low-memory-pilot-20261029')
EVIDENCE = ROOT / '_work/cataphract-full-variants-20261028/low_memory_pilot_20261029'
BANK = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(FROZEN))
import reference
from export_action import Shadow
from pilot import Recorder

assert Path(reference.__file__).resolve() == HERE / 'reference.py'
assert Path(sys.modules['capture'].__file__).resolve() == FROZEN / 'capture.py'
assert Path(sys.modules[Recorder.__module__].__file__).resolve() == HERE / 'pilot.py'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=list(reference.SCENARIOS), required=True)
    for name in ['source-ref', 'bank', 'out', 'evidence']:
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output, evidence, bank = Path(args.out).resolve(), Path(args.evidence).resolve(), Path(args.bank).resolve()
    assert bank == BANK, 'Use the retained measured bank recipes; no synthesized inputs'
    assert output == REVIEW / 'cache_only' / args.action
    assert evidence == EVIDENCE / 'cache_only' / args.action
    assert not output.exists() and not evidence.exists(), 'Preserve all prior pilot/reference/failure files'
    recipe_path = bank / args.action / 'recipe.json'
    recipe = reference.read(recipe_path)
    reference.frozen_sources(recipe)
    item = next(v for v in reference.read(FROZEN / 'inputs.json')['actions'] if v['action'] == args.action)
    assert recipe['action'] == item
    retained_recipe = reference.pin(recipe_path)
    executed = []
    for name in ['cache_capture.py', 'cache_pilot.py', 'policy.py', 'reference.py', 'pilot.py']:
        path = HERE / name
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.source_ref + ':' + path.relative_to(ROOT).as_posix()])
        assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted cache-only pilot: ' + name
        executed.append(reference.pin(path))
    output.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    reference.save(evidence / 'recipe.json', recipe)
    module = importlib.util.spec_from_file_location('cat_cache_only_native_capture', HERE / 'cache_capture.py')
    candidate = importlib.util.module_from_spec(module)
    module.loader.exec_module(candidate)
    recorder = Recorder(evidence)
    recorder.record('factory')
    extra, shadows = {}, {}
    for style in ['lamellar', 'scale']:
        for shape, shield in [('almond_kite', 'almond_kite/chevrons_white'), ('sentinel_round', None), ('long_kite', 'long_kite/chevrons_white')]:
            key = 'shadow_' + style + '_' + shape
            if shield:
                extra[key] = dict(style=style, shield=shield)
            shadows[key] = key if shield else 'core_' + style + '_steel'
    capture = candidate.LowMemoryCapture(item, evidence / 'temporary', extra=extra, mask_mode='native')
    recorder.record('constructed', capture)
    keys = [key for key in capture.cases if not key.startswith('shadow_')]
    assert len(keys) == len(set(keys)) == 74
    groups = [keys[:14], keys[14:44], keys[44:]]
    rows, timings = [], []

    def packet(phase, face, key, value):
        assert value[:4] in (b'CLY1', b'CSH1')
        name = args.action + f'_p{phase}_f{face}_' + key + ('.csh' if value[:4] == b'CSH1' else '.cly')
        with (output / name).open('xb') as stream:
            stream.write(value)
        rows.append(dict(action=args.action, phase=phase, face=face, part=key, file=name,
                         bytes=len(value), sha256=hashlib.sha256(value).hexdigest()))

    worker = Shadow(evidence)
    try:
        for phase in reference.SCENARIOS[args.action]:
            began = time.monotonic()
            capture.snapshot(item['frames'][phase])
            recorder.record('snapshot_' + str(phase), capture)
            for face in range(8):
                for index, group in enumerate(groups):
                    rendered = capture.batch(group, face)
                    assert set(rendered) == set(group)
                    for key, (value, _, _) in rendered.items():
                        packet(phase, face, key, value)
                    rendered.clear(); capture.rows.clear()
                    recorder.record(f'phase_{phase}_face_{face}_group_{index}', capture)
                for key, native in shadows.items():
                    packet(phase, face, key, worker.packet(capture, native, face))
            timings.append(dict(phase=phase, seconds=time.monotonic() - began))
            recorder.record('phase_' + str(phase) + '_complete', capture)
        guard = capture.verify()
        recorder.record('source_guard_passed', capture)
    finally:
        worker.close()
    count = len(reference.SCENARIOS[args.action]) * 8 * 80
    assert len(rows) == count and len({(row['phase'], row['face'], row['part']) for row in rows}) == count
    assert guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True
    assert reference.pin(recipe_path) == retained_recipe
    canvas = capture.native_cfg['canvas']
    result = dict(schema='cat-low-memory-packets/1', directory=str(output),
         scenarios=[dict(action=args.action, phases=reference.SCENARIOS[args.action], width=canvas['width'],
                         height=canvas['height'], groundY=canvas['height'] - canvas['pivot_px'][1])],
         packets=rows, source_ref=args.source_ref, core=reference.CORE, executed=executed,
         implementation='frozen-all-tiles-clean-cache-v1', retained_recipe=retained_recipe,
         source_guard=guard, phase_seconds=timings, total_seconds=time.monotonic() - recorder.start, stages=recorder.stages,
         limits='Cache-only three-phase/two-action/all-eight-facing candidate; qualification/full export/game acceptance separate.')
    reference.save(evidence / 'manifest.json', result)
    print('## CACHE ONLY PILOT CLOSED ' + str(dict(action=args.action, packets=count, manifest=reference.pin(evidence / 'manifest.json'))), flush=True)


if __name__ == '__main__':
    main()
