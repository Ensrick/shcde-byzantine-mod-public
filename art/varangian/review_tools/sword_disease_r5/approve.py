"""Record the author's source-motion verdict, preserving frozen proposal evidence."""
import json, subprocess, importlib.util, hashlib
from pathlib import Path

R = Path(__file__).absolute().parents[4]
H = Path(__file__).parent
O = R / 'art/varangian/review/sword_disease_r5'
digest = '611922f1e821886692a96fcc20a4dc283f08288e875ea06d8ea19331eebaf69a'
assert hashlib.sha256((O / 'Varangian_Sword_Disease_R5.blend').read_bytes()).hexdigest() == digest
rows = []
head = lambda p: subprocess.check_output(['git', 'show', 'HEAD:' + p], cwd=R).decode('utf-8')

def replace(path, old, new):
    assert head(path).count(old) == 1 and (R / path).read_text(encoding='utf-8').count(old) == 1, path
    rows.append({'path': path, 'text': '', 'replace': [[old, new]]})

p = 'art/varangian/APPROVALS.md'
old = next(x for x in head(p).splitlines() if x.startswith('| Sword-and-shield disease death R5 '))
replace(p, old, old.replace('PROPOSED 2026-10-08; author verdict pending', '3D-APPROVED 2026-10-08: "Ok, good!"').replace('Author review; sprite export/install/live acceptance remain separate', 'Freeze approved source motion; sprite export/install/live acceptance remain separate'))
p = 'art/varangian/CHECKLIST_SWORD_SHIELD.md'
old = next(x for x in head(p).splitlines() if x.startswith('| 6 |'))
replace(p, old, old.replace('PROPOSED 2026-10-08; author verdict pending', '3D-APPROVED 2026-10-08: "Ok, good!"').replace('Author review of complete fall and hold', 'Freeze for the complete-unit sprite review'))
old = next(x for x in head(p).splitlines() if x.startswith('| 7 |'))
replace(p, old, old.replace('Author on the current model', 'Reuse the approved R5 fall with blood splatter'))
replace(p, 'approvals: 3 of 9 complete;', 'approvals: 4 of 9 complete;')

data = json.loads((R / 'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
parent = next(x for x in data['deliverables'] if x['id'] == 'U-VAR')
item = next(x for x in parent['items'] if x['id'] == 'U-VAR-01')
for obj, key, value in (
    (parent, 'current_parts', parent['current_parts'].replace('R5 force-pulse preview proposed, author verdict pending', 'R5 force-pulse death 3D-approved 2026-10-08')),
    (item, 'evidence', item['evidence'].replace('R5 PROPOSED 2026-10-08', 'R5 3D-APPROVED 2026-10-08: "Ok, good!"').replace('Author acceptance, other sword actions and complete export/install/live review remain pending', 'Other sword action verdicts and complete export/install/live review remain pending')),
):
    old = json.dumps(key) + ': ' + json.dumps(obj[key], ensure_ascii=False)
    new = json.dumps(key) + ': ' + json.dumps(value, ensure_ascii=False)
    assert old != new
    replace('PROJECT_WORK_ITEMS.json', old, new)
    obj[key] = value

spec = importlib.util.spec_from_file_location('board', R / 'tools/project_work_items.py')
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
rendered = board.render(data).decode('utf-8').splitlines()
for prefix in ('| U-VAR |', '| U-VAR-01 -'):
    old = next(x for x in head('ISSUES.md').splitlines() if x.startswith(prefix))
    new = next(x for x in rendered if x.startswith(prefix))
    replace('ISSUES.md', old, new)
rows.append({'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-08 Sol (ChatGPT Codex), Varangian sword disease death R5 3D-APPROVED: author "Ok, good!"; scene ' + digest + '. Checklist now credits4/9 source actions. Next: melee version of the approved fall with blood splatter. Original proposal receipts and prior failures retained; no export/install/live acceptance claimed.'})

verdict = {'state': '3D-APPROVED', 'date': '2026-10-08', 'author_quote': 'Ok, good!', 'candidate_sha256': digest, 'scope': 'Complete sword-and-shield disease death R5 source motion shown in the preceding game/quarter/side preview. No sprite or in-game acceptance.', 'proposal_commit': 'd39a341de4', 'frozen_proposal_receipts_retained': True}
(H / 'author_verdict.json').write_text(json.dumps(verdict, indent=2), encoding='utf-8')
case = json.loads((H / 'case.json').read_text(encoding='utf-8'))
case.update(state='3D-APPROVED', author_review='3D-APPROVED 2026-10-08: "Ok, good!"', author_verdict='author_verdict.json', scope='Force-pulse/guided-settle source motion approved by the author; appearance, rig and frozen proposal evidence retained. No game integration or acceptance.')
(H / 'case.json').write_text(json.dumps(case, indent=2), encoding='utf-8')
whole = [(H / n).relative_to(R).as_posix() for n in ('approve.py', 'README.md', 'case.json', 'author_verdict.json')]
(O / 'approval_spec.json').write_text(json.dumps({'whole': whole, 'rows': rows}, indent=2), encoding='utf-8')
(O / 'approval_message.txt').write_text('art(varangian): record sword death R5 approval\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
print('R5_AUTHOR_APPROVAL_PREPARED', digest)
