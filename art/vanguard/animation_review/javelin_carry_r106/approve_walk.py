"""Record approval of the displayed corrected-grip walk only."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
REPO = HERE.parents[3]
m = json.loads((HERE / 'manifest_walk.json').read_text())
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
approval = {
    'state': '3D-APPROVED', 'date': '2026-10-07',
    'author_quote': 'Good next?',
    'scene': m['scene'], 'sha256': m['sha256'],
    'scope': 'Displayed R106 three-javelin walk with corrected spare-shaft grasp. Original approved gait preserved. Sprint, reduced counts, native migration/export and game acceptance are separate.'
}
(HERE / 'approval_walk.json').write_text(json.dumps(approval, indent=2) + '\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text())
item = d['javelin_walk_grip_r106']
assert item['sha256'] == m['sha256']
item.update(status='3D-APPROVED corrected-grip equipped walk; no export/install', author_review=approval['author_quote'], approval='javelin_carry_r106/approval_walk.json')
p.write_text(json.dumps(d, indent=2) + '\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text()
row = '| Corrected-grip equipped walk (R106) | 3D-APPROVED | animation_review/javelin_carry_r106/approval_walk.json; scene SHA256 ' + m['sha256'] + ' | Author: "Good next?" (2026-10-07), after displayed front-quarter complete walk | Corrected sprint remains separately reviewable; reduced-count kits/native migration/export and game QA remain open. |'
if '| Corrected-grip equipped walk (R106) |' not in s:
    p.write_text(s.rstrip() + '\n\n' + row + '\n')
p = AR / 'GAME_STATE_CHECKLIST.md'
s = p.read_text()
old = next(r for r in s.splitlines() if r.startswith('| Walk/run with javelin |'))
new = '| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R101/R102 gait motion approved; R106 corrected-grip walk now 3D-approved 2026-10-07; corrected-grip sprint remains separately reviewable | Reduced-count visual coverage and native migration/export remain |'
p.write_text(s.replace(old, new, 1))
p = REPO / 'PROJECT_WORK_ITEMS.json'
d = json.loads(p.read_text())
item = next(i for parent in d['deliverables'] if parent['id'] == 'U-VAN' for i in parent['items'] if i['id'] == 'U-VAN-02')
assert item['status'] == 'open'
item['evidence'] = 'R105 grip/relaxed idle, corrected-grip R106 walk, R108 attentive idle and complete R111 revised throw 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. Corrected sprint and reduced-count coverage/native export remain open; no current throw install or game acceptance.'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('R106 walk approved; sprint and count/native coverage remain separate.')
