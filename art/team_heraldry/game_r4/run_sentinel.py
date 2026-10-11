"""Queue exact legacy and currently installed dense Sentinel action recipes."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--bank', choices=('gold', 'white'), required=True)
p.add_argument('--route', choices=('r66', 'r67', 'r70', 'r72', 'r77', 'r82'))
a = p.parse_args()
sys.path.insert(0, str(ROOT / 'art/sentinel/game_ready_r66'))
import slots
patterns = json.loads((ROOT / 'art/sentinel/review/team_palette_r64/APPROVED_PATTERNS.json').read_bytes())['patterns']
base = a.out / 'Sentinel/baseline'
base.mkdir(parents=True, exist_ok=True)
approved = json.loads((ROOT / 'art/sentinel/game_ready_r82/case.json').read_bytes())['source']
baseline = {'approved_scene': approved, 'patterns': []}
for i, pattern in enumerate(patterns):
    source = ROOT / 'art/sentinel' / pattern['candidate']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == pattern['candidate_sha256']
    baseline['patterns'].append({**pattern, 'number': i+1, 'resolved_input': str(source)})
(base / 'baseline.json').write_text(json.dumps(baseline, indent=2) + '\n')
assert hashlib.sha256((ROOT / approved['path']).read_bytes()).hexdigest() == approved['sha256']
gold = {'chi_rho', 'tetragrammatic_cross', 'four_discs_cross', 'scalloped_star'}
routes = [('r66', list(slots.BLOCKS)), ('r67', ['sweep']), ('r70', ['chop', 'sweep', 'chop_to_sweep', 'sweep_to_chop']), ('r72', ['chop', 'sweep', 'chop_to_sweep', 'sweep_to_chop']), ('r77', ['draw_level', 'aim_level', 'release_level', 'draw_up', 'aim_up', 'release_up', 'draw_down', 'aim_down', 'release_down', 'alert', 'relaxed']), ('r82', ['dig'])]
for route, blocks in routes:
    if a.route and route != a.route: continue
    for i, pattern in enumerate(patterns):
        if a.bank == 'white' and pattern['key'] not in gold: continue
        out = a.out / 'Sentinel' / a.bank / route / ('pattern_' + str(i+1))
        out.mkdir(parents=True, exist_ok=True)
        for block in blocks:
            if (out / 'raw' / block / 'frames.json').exists():
                print('REUSE', a.bank, route, i+1, block, flush=True)
                continue
            log = out / (block + '_' + str(int(time.time())) + '.log')
            audit = out / (block + '_source_colors.json')
            command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '-b', '-t', '2', '--factory-startup', '--python-exit-code', '1']
            if route == 'r82': command.append(str(ROOT / approved['path']))
            command += ['--python', str(HERE / 'render_sentinel.py'), '--', '--route', route, '--bank', a.bank, '--audit', str(audit), '--out', str(out), '--pattern', str(i+1)]
            if route == 'r82': command += ['--baseline', str(base), '--device', 'GPU', '--bounded']
            else: command += ['--block', block]
            print('START', a.bank, route, i+1, block, flush=True)
            with log.open('wb') as f:
                result = subprocess.run(command, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
            assert result.returncode == 0, (log, result.returncode)
            assert (out / 'raw' / block / 'frames.json').exists(), log
            print('COMPLETE', a.bank, route, i+1, block, flush=True)
print('SENTINEL SOURCE BANK COMPLETE', a.bank, flush=True)
