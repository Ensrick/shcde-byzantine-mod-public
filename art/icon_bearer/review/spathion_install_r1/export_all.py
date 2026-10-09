"""Export frozen rigid-gear replacement through the existing sprite pipeline.

System Python: export_all.py --blender <exe> --out <new directory>.
Every Blender output path is absolute. One GPU process at a time; no game use.
"""
import argparse
import hashlib
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TOOLS = REPO / 'runtime/preview/tools'
sys.path.insert(0, str(TOOLS))

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def run(cmd, log):
    with log.open('w', encoding='utf-8') as f:
        proc = subprocess.run([str(s) for s in cmd], cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
    if proc.returncode:
        raise RuntimeError(f'{log.name}: process failed ({proc.returncode}); preserve log before correction')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--blender', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    plans = [('icon_bearer_final', 'base', 'ICON_BEARER_SCENE', [
        ('walk', ['walk']), ('run', ['run']), ('idle', ['idle', 'heal']),
        ('arrow', ['death_arrow']), ('melee', ['death_struck', 'death_doubled'])]),
        ('icon_bearer_attacks', 'attacks', 'ICON_BEARER_ATTACK', [('thrust', ['thrust']), ('cut', ['cut'])]),
        ('icon_bearer_victory', 'victory', None, [('victory', ['victory'])])]
    common = ['runtime/preview/tools/render_identity_sprites.py', 'art/hoplite/sprites/render_sprites.py',
              'art/hoplite/sprites/finish_sprites.py', 'art/hoplite/sprites/sprite_config.json',
              'runtime/preview/tools/build_preview_assets.py', 'runtime/preview/tools/identity_gear.py']
    frozen = {}
    for module_name, bank, env, jobs in plans:
        spec = importlib.import_module('unit_' + module_name)
        inputs = sorted(set(list(spec.INPUTS) + common))
        frozen.update({p: sha(REPO / p) for p in inputs})
    (out / 'frozen_inputs.json').write_text(json.dumps(frozen, indent=2))
    for module_name, bank, env, jobs in plans:
        work = out / bank; work.mkdir(exist_ok=True)
        spec = importlib.import_module('unit_' + module_name)
        blocks = []
        for value, selected in jobs:
            blocks += selected
            if env:
                os.environ[env] = value
            print('RENDER START', bank, selected, flush=True)
            run([args.blender, '--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
                 '--python', TOOLS / 'render_identity_sprites.py', '--', '--unit', module_name,
                 '--out', work, '--blocks', *selected, '--samples', '8', '--resume'], work / (value + '.log'))
            print('RENDER DONE', bank, selected, flush=True)
        assert all(sha(REPO / p) == h for p, h in frozen.items()), 'An export input changed'
        run([sys.executable, REPO / 'art/hoplite/sprites/finish_sprites.py', '--raw', work / 'raw',
             '--out', work / 'frames', '--groups', *blocks], work / 'finish.log')
        run([sys.executable, TOOLS / 'build_preview_assets.py', '--unit', spec.UNIT, '--replace', work / 'frames',
             '--max-slot', str(spec.MAX_SLOT), '--out', out / 'bundle', '--preserve-team-colour',
             '--team-mask-strength', '1.0'], work / 'pack.log')
        atlas = out / 'bundle' / spec.UNIT / spec.FILE
        check = 'verify_atlas.py' if bank == 'attacks' else 'verify_victory_atlas.py' if bank == 'victory' else None
        if check:
            run([sys.executable, REPO / 'runtime/icon-bearer/checks' / check, atlas], work / 'atlas_checks.log')
        else:
            run([sys.executable, TOOLS / 'identity_coverage.py', atlas], work / 'atlas_checks.log')
        gear = json.loads(subprocess.check_output([sys.executable, TOOLS / 'identity_gear.py', work / 'raw', *blocks], cwd=REPO))
        provenance = dict(schema='icon-bearer-spathion-export/1', unit=spec.UNIT, file=spec.FILE, blocks=blocks,
            head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
            inputs={p: dict(sha256=frozen[p], localChanges=False) for p in sorted(set(list(spec.INPUTS) + common))},
            gear=gear, samples=8, teamColour='native rendered team mask strength 1.0',
            buildNote='Approved R3 rigid prop mesh substitution; immutable original action scenes and native clocks')
        (atlas.parent / 'sources.json').write_text(json.dumps(provenance, indent=2))
        print('PACK DONE', spec.UNIT, flush=True)
    assert all(sha(REPO / p) == h for p, h in frozen.items()), 'An export input changed'
    print('ALL THREE BANKS EXPORTED', flush=True)

if __name__ == '__main__':
    main()
