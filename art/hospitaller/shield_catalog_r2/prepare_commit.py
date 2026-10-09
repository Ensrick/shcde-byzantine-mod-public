"""Prepare a path-owned catalogue commit without sweeping a shared index or log."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
whole = [str(path.relative_to(REPO)).replace('\\', '/') for path in sorted(HERE.iterdir()) if path.suffix in ('.py', '.json', '.md')]
row = next(line for line in (REPO / 'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if '| ~~Comprehensive Downloads shield catalogue R2~~ |' in line)
spec = dict(whole=whole, rows=[dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=row)])
(args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
(args.out / 'message.txt').write_text('art(hospitaller): catalogue downloaded shield models and new heaters\n')
print(json.dumps(dict(whole=whole, rows=1)))
