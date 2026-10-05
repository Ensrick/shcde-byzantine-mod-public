"""Record explicit author approval against the immutable R94 review scene."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]

def read(path):
    return json.loads(path.read_text())

def write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')

m = read(HERE / 'manifest.json')
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
assert m['sha256'] == '45e29d189196e2fb5a9c8399610edbecef24d7e43e57094b263ee94473f48c9b'
e = dict(status='accepted_complete_ladder', author_quote='Excellent! What else do we need?',
         scene_sha256=m['sha256'], action=m['action'], review_commit='a4b669c2',
         recorded_utc=datetime.now(timezone.utc).isoformat(),
         scope='Displayed R94 corrected complete climb only; native migration, export and in-game acceptance remain separate.')
if (HERE / 'approval.json').exists():
    previous = read(HERE / 'approval.json')
    assert previous['scene_sha256'] == e['scene_sha256'] and previous['author_quote'] == e['author_quote']
    e = previous
write(HERE / 'approval.json', e)
m.update(author_review=e['status'], author_review_evidence=e['author_quote'],
         status='Author-approved complete R94 ladder climb; native migration/export and in-game review remain pending.')
write(HERE / 'manifest.json', m)
p = HERE.parent / 'CURRENT_REVIEW.json'
d = read(p)
d['ladder_review_r94'].update(author_review=e['status'], author_review_evidence=e['author_quote'], status=m['status'])
d['ladder_review_r93']['status'] = 'Superseded by author-approved R94 lower-left-shoulder correction; source preserved.'
write(p, d)
case = REPO / 'art/reference_workflow/cases/vanguard-ladder-arm-r94'
d = read(case / 'case.json')
d['author_review'] = e
write(case / 'case.json', d)
(case / 'NEXT.md').write_text('# R94 climb approved\n\nPreserve the exact scene and complete action. Consult art/vanguard/animation_review/GAME_STATE_CHECKLIST.md for native coverage versus current-model reviews. Do not select a new action from the historical queue. Existing death sounds require no new recordings. Native migration, eight-facing sprite export and installation remain separate.\n')
p = HERE / 'DESIGN.md'
note = '\n## Author approval\n\n"Excellent! What else do we need?" approves the displayed complete R94 climb at the recorded scene hash. Preserve the corrected shoulder and grip. Native migration/export and in-game review remain pending.\n'
s = p.read_text()
if '## Author approval' not in s:
    p.write_text(s + note)
p = REPO / 'art/vanguard/APPROVALS.md'
s = p.read_text()
lines = s.splitlines()
for i, line in enumerate(lines):
    if line.startswith('| Ladder climb, shield on back and sword sheathed |'):
        lines[i] = '| Ladder climb, shield on back and sword sheathed | 3D-APPROVED | animation_review/ladder_arm_r94/approval.json, scene SHA256 ' + m['sha256'] + '; review commit a4b669c2 | "Excellent! What else do we need?" | Native migration, export and in-game review |'
p.write_text('\n'.join(lines) + '\n')
print('R94 approval recorded; frozen scene unchanged.')
