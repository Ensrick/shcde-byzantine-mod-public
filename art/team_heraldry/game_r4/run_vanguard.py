"""All current installed kite/triangular source banks; no new actions or gear."""
import argparse
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--bank', choices=('gold', 'white'), required=True)
p.add_argument('--shape', choices=('kite', 'triangular'), required=True)
a = p.parse_args()
plans = [Path('C:/CodexArtWork/vanguard-game-r135/plan.json'), Path('C:/CodexArtWork/vanguard-game-r138-dig-fixed/plan.json')] if a.shape == 'kite' else [Path('C:/CodexArtWork/vanguard-game-r138-triangle-fixed/plan.json')]
gold = {'chi_rho_gold', 'cross_bs_gold', 'four_discs_gold', 'chevrons_gold', 'diagonal_gold'}
out = a.out / 'Vanguard' / a.bank / a.shape
out.mkdir(parents=True, exist_ok=True)
(out / 'logs').mkdir(exist_ok=True)
for plan_path in plans:
    plan = json.loads(plan_path.read_bytes())
    for group in plan['groups']:
        for pattern in plan['patterns']:
            if a.bank == 'white' and pattern['key'] not in gold: continue
            if (out / 'raw' / pattern['key'] / group['name'] / 'frames.json').exists():
                print('REUSE', a.bank, a.shape, pattern['key'], group['name'], flush=True)
                continue
            log = out / 'logs' / (group['name'] + '_' + pattern['key'] + '_' + str(int(time.time())) + '.log')
            command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '-b', '-t', '2', '--factory-startup', '--python-exit-code', '1', '--python', str(HERE / 'render_vanguard.py'), '--', '--bank', a.bank, '--shape', a.shape, '--output', str(out), '--plan', str(plan_path), '--group', group['name'], '--patterns', pattern['key']]
            print('START', a.bank, a.shape, pattern['key'], group['name'], flush=True)
            with log.open('wb') as f:
                result = subprocess.run(command, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
            assert result.returncode == 0, (log, result.returncode)
            assert (out / 'raw' / pattern['key'] / group['name'] / 'frames.json').exists(), log
            print('COMPLETE', a.bank, a.shape, pattern['key'], group['name'], flush=True)
print('VANGUARD SOURCE BANK COMPLETE', a.bank, a.shape, flush=True)
