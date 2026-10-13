"""Prepare exact owned checkpoint rows without sweeping the shared index."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'run_mantle_r24'))
from record_rejection import write

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
head_board = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
item = next(item for parent in head_board['deliverables'] if parent['id'] == 'X-ORDERS'
            for item in parent['items'] if item['id'] == 'X-ORDERS-03')
assert item['status'] == 'open'
old = item['evidence']
extra = (' R25 RUN IN PROGRESS2026-10-13: author rejects R24H scarf/bunching at helmet. '
    'Exact native mass0.3 to0.6 and wind-off isolation both fail appearance; preserved. '
    'Second review reproduces3collapsed edges/6degenerate triangles/78disjoint rest crossings; clean same-topology R12 chart has0. '
    'Direct run-pose fitting cannot meet unchanged0.2guard. Clean relaxed initialization retains current sewing/UV/material/attachment, original mass/headwind/final R23 run; actual481 halfphase body/gear drift below2e-6 and starting body/board crossings0. '
    'Fresh native bake/complete motion and final contacts remain pending; static initial image is not baked motion. '
    'Alert unchanged/unreviewed, no export/runtime/install/game/desktop. art/hospitaller/run_mantle_weight_r25/INCIDENT.md and code_review.json.')
checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
head_checklist = subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:'+checklist]).decode()
old_row = next(row for row in head_checklist.splitlines() if row.startswith('| Run/sprint |'))
new_row = ('| Run/sprint | R25 RUN IN PROGRESS: R24 scarf appearance rejected; mass-only/wind-off fail. Invalid rest input reproduced; clean mapped chart/relaxed startup/actual-skin inputs verified, fresh bake pending. R23 body/head/gear/colour/wind/frozen cloak and unreviewed alert preserved; run_mantle_weight_r25/INCIDENT.md | Complete baked motion/contact/author review; periodic seam, alternate combinations and runtime joins |')
head_log = subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:WORK_LOG.md']).decode()
log = (REPO / 'WORK_LOG.md').read_text(encoding='utf-8')
owned_log = [line for line in log.splitlines() if line.startswith(('2026-10-13 Sol R25 CHECKPOINT:',
    '2026-10-13 Sol R25 INVESTIGATION:', '2026-10-13 Sol R25 STARTUP CHECKPOINT:')) and line not in head_log]
assert len(owned_log) == 3
whole = [path.relative_to(REPO).as_posix() for path in HERE.iterdir() if path.suffix in ('.py', '.md', '.json')]
rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(old)[1:-1], json.dumps(old+extra)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, old+extra]]),
        dict(path=checklist, text='', replace=[[old_row, new_row]]),
        dict(path='WORK_LOG.md', text='\n'+'\n\n'.join(owned_log)+'\n')]
write(args.out / 'spec.json', dict(whole=whole, rows=rows))
(args.out / 'message.txt').write_text('investigate(hospitaller): isolate mantle weight and repair native startup\n\nPreserve failed weight/wind trials and invalid-rest evidence.\nClean chart and captured source-motion initialization verified.\nFresh bake still pending; no appearance/release acceptance.\n\nAgent: Sol (ChatGPT Codex)\n')
print('R25 CHECKPOINT SPEC', len(whole), len(rows), flush=True)
