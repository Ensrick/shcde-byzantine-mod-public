"""Sequential resumable source render queue; stop on the first failed production job."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--plan', type=Path, required=True)
parser.add_argument('--bank', choices=('gold', 'white'), required=True)
parser.add_argument('--pattern')
args = parser.parse_args()
plan = json.loads(args.plan.read_bytes())
out = Path(plan['output'])
frozen = json.loads((out / 'hoplite_inputs.json').read_bytes())
patterns = list(frozen['patterns']) if args.bank == 'gold' else ['chi_rho', 'tetragrammatic_cross', 'four_discs_cross', 'scalloped_star']
if args.pattern:
    assert args.pattern in patterns
    patterns = [args.pattern]
groups = list(json.loads((out / 'hoplite_config.json').read_bytes())['blocks'])
logs = out / ('Hoplite_queue_' + args.bank)
logs.mkdir(exist_ok=True)
progress = {'bank': args.bank, 'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'jobs': []}
creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
for pattern in patterns:
    for beard in frozen['beards']:
        for kind in ('body', 'dig'):
            raw = out / 'Hoplite' / args.bank / 'render' / pattern / beard / 'raw'
            expected = groups if kind == 'body' else ['dig_private']
            if all((raw / group / 'frames.json').exists() for group in expected):
                print('REUSE complete', args.bank, pattern, beard, kind, flush=True)
                continue
            label = '_'.join((kind, pattern, beard))
            log = logs / (label + '.log')
            if log.exists():
                log = logs / (label + '_' + str(int(time.time())) + '.log')
            command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe',
                       '-b', '-t', '2', '--factory-startup', '--python-exit-code', '1',
                       '--python', str(HERE / 'render_hoplite.py'), '--', '--plan', str(args.plan),
                       '--bank', args.bank, '--pattern', pattern, '--beard', beard, '--kind', kind]
            if kind == 'body':
                command += ['--blocks', *groups, '--resume', '--samples', '64']
            print('START', args.bank, label, flush=True)
            started = time.monotonic()
            with log.open('wb') as stream:
                result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                        creationflags=creationflags)
            row = {'job': label, 'exit': result.returncode,
                   'seconds': round(time.monotonic() - started, 1), 'log': str(log),
                   'log_sha256': hashlib.sha256(log.read_bytes()).hexdigest()}
            progress['jobs'].append(row)
            (logs / 'progress.json').write_text(json.dumps(progress, indent=2) + '\n')
            assert result.returncode == 0, row
            assert all((raw / group / 'frames.json').exists() for group in expected), row
            print('COMPLETE', label, row['seconds'], flush=True)
progress['complete'] = True
(logs / 'progress.json').write_text(json.dumps(progress, indent=2) + '\n')
print('COMPLETE HOPLITE SOURCE BANK', args.bank, flush=True)
