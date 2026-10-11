"""Resumable complete main/private Icon Bearer source render, original quality."""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--bank', choices=('gold', 'white'), required=True)
a = p.parse_args()
jobs = [('icon_bearer_final', 'base', 'ICON_BEARER_SCENE', [('walk', ['walk']), ('run', ['run']), ('idle', ['idle', 'heal']), ('arrow', ['death_arrow']), ('melee', ['death_struck', 'death_doubled'])]),
        ('icon_bearer_attacks', 'attacks', 'ICON_BEARER_ATTACK', [('thrust', ['thrust']), ('cut', ['cut'])]),
        ('icon_bearer_victory', 'victory', None, [('victory', ['victory'])])]
for module, kind, env, groups in jobs:
    out = a.out / 'IconBearer' / a.bank / kind
    out.mkdir(parents=True, exist_ok=True)
    for value, blocks in groups:
        if all((out / 'raw' / b / 'frames.json').exists() for b in blocks):
            print('REUSE', a.bank, kind, value, flush=True)
            continue
        child = dict(os.environ)
        if env: child[env] = value
        log = out / (value + '_' + str(int(time.time())) + '.log')
        command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '-b', '-t', '2', '--factory-startup', '--python-exit-code', '1', '--python', str(HERE / 'render_icon.py'), '--', '--bank', a.bank, '--out', str(out), '--unit', module, '--blocks', *blocks, '--samples', '8', '--resume']
        print('START', a.bank, kind, value, flush=True)
        with log.open('wb') as f:
            result = subprocess.run(command, cwd=ROOT, env=child, stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        assert result.returncode == 0, (log, result.returncode)
        assert all((out / 'raw' / b / 'frames.json').exists() for b in blocks), log
        print('COMPLETE', a.bank, kind, value, flush=True)
print('ICON SOURCE BANK COMPLETE', a.bank, flush=True)
