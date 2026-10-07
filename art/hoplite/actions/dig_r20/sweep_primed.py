"""Sweep body turn / shovel heading / right-hand placement for the primed key: runs ik_key.py in scan mode
(left arm anatomical search only) per configuration and prints the best valid left arm.
Usage: py -3 sweep_primed.py BASE.json"""
import json, subprocess, sys, itertools
from pathlib import Path
H = Path(__file__).resolve().parent
B = r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"
M = str(H.parents[1] / 'sleeve_join_r1' / 'model' / 'hoplite_sleeve_join.blend')
base = json.loads((H / sys.argv[1]).read_text())
grid = json.loads(sys.argv[2])
keys = list(grid)
for vals in itertools.product(*grid.values()):
    d = json.loads(json.dumps(base)); d['scan_only'] = True
    for k, v in zip(keys, vals):
        d[k] = v
    d.pop('right_grip', None) if 'right_grip_body' in d else None
    tmp = H / 'out' / 'sweep_tmp.json'; tmp.write_text(json.dumps(d))
    r = subprocess.run([B, '-b', M, '--factory-startup', '-t', '2', '--python', str(H / 'ik_key.py'), '--', 'out/sweep_tmp.json', 'out/key', 'sweep'],
                       capture_output=True, text=True, cwd=H)
    line = [l for l in r.stdout.splitlines() if l.startswith('SCAN')]
    sh = [l for l in r.stdout.splitlines() if l.startswith('SHOVEL')]
    print(dict(zip(keys, vals)), sh[0][7:] if sh else '', line[0][5:] if line else r.stdout[-300:], flush=True)
