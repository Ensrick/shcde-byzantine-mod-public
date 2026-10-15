import json, subprocess, sys
from pathlib import Path
from common import R, H
sys.path.insert(0, str(R / 'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
x = json.loads((H / 'REVIEW_RECEIPT.json').read_text())
assert x['visual_native_frames'] == 489 and not x['author_approved']

def head(path):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path], text=True, encoding='utf-8')

def row(path, prefix):
    rows = [s for s in head(path).splitlines() if s.startswith(prefix)]
    assert len(rows) == 1
    return rows[0]

cp = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
a = row(cp, '| 8 | Death B (arrow) |')
b = '| 8 | Death B (arrow) | B3 arrow death | [Weighted axe arrow R1](review_tools/axe_arrow_death_r1/README.md): approved axe fall/normal hands/fitted shield/independent axe release/native continuous cloak preserved; original approved sword R5 arrow embedded in torso; no melee blood. Three complete native game/quarter/side clips | PROPOSED complete motion; author pending.325 half-frame exact protected-motion checks,321 actual arrow/gear/cloth/floor samples;489 native frames in21 banks plus8 proofs self-inspected. Source physics/fitting and fast shield-roll limits retained | Author verdict on arrow death, then ladder climb. No export/install/game acceptance | [ ] |'
board = 'PROJECT_WORK_ITEMS.json'
lines = head(board).splitlines()
i = next(i for i, s in enumerate(lines) if '"id": "U-VAR-02"' in s)
j = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith('"evidence":'))
old = lines[j]
value = json.loads('{' + old.strip().rstrip(',') + '}')['evidence']
value += (' October14 axe arrow death R1 complete PROPOSED author pending, candidate ' + x['candidate_sha256']
          + '. Approved weighted axe fall and normal hands/forearm band/independent axe release/native continuous cloak preserved exactly at325 half-frame poses; source arrow body equivalence0 and original arrow geometry retained with declared rigid arrow-only angle fit about the same torso entry to clear dropped axe.321 actual arrow/gear/cloth/floor samples with50mm intentional entry neighbourhood, no melee blood.489 complete native game/quarter/side frames in21 banks plus8 native proofs self-inspected; three30fps full MP4s. Native import-list alias and original feather/axe contacts reproduced and preserved before correction. Source scope/physics/garment/floor limits explicit. Sword9/9 and axe6/9 displayed approvals retained; arrow author pending, then climb. No export/install/runtime/game/desktop/Downloads. Evidence art/varangian/review_tools/axe_arrow_death_r1/REVIEW_RECEIPT.json.')
new = old[:len(old) - len(old.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','
claim = row('WORK_LOG.md', '2026-10-14 Sol CLAIM axe arrow death R1:')
release = ('2026-10-14 Sol COMPLETE PREVIEW/RELEASE axe arrow death R1: ' + x['candidate_sha256']
           + '; exact approved axe fall/hands/gear/cloak and original arrow geometry with declared arrow-only rigid fit.325 protected half-frame poses,321 actual arrow contact samples,489 native frames/21 banks/8 proofs and three full MP4s self-inspected. Preserved source pins, failed feather/axe contact candidate and native import regression. Sword9/9 and axe6/9 retained; author pending, next climb. Source physics/fitting/fast board-roll limits explicit; no export/install/runtime/game/desktop/Downloads.')
approval = '| 2026-10-14 | Sol, axe/shield arrow death R1 | PROPOSED; author pending | Approved weighted axe fall with original fitted sword R5 arrow, no melee blood; normal hands/fitted forearm band/independent axe release/native connected cloak preserved | [Preview](review_tools/axe_arrow_death_r1/README.md), [receipt](review_tools/axe_arrow_death_r1/REVIEW_RECEIPT.json):325 protected/321 actual arrow surface samples,489 native frames/21 banks/8 proofs/three full MP4s | Source physics/garment/floor/fast shield-roll limits retained; no export/install/game acceptance |'
commit(R, {'whole': [f.relative_to(R).as_posix() for f in H.iterdir() if f.is_file() and f.suffix in ['.py', '.md', '.json']],
           'rows': [{'path': cp, 'text': '', 'replace': [[a, b]]},
                    {'path': board, 'text': '', 'replace': [[old, new]]},
                    {'path': 'WORK_LOG.md', 'text': '', 'replace': [[claim, claim.replace(' Sol CLAIM ', ' Sol RELEASED CLAIM ', 1)]]},
                    {'path': 'WORK_LOG.md', 'after': None, 'text': release},
                    {'path': 'art/varangian/APPROVALS.md', 'after': None, 'text': approval}]},
       'art(varangian): preview weighted axe arrow death\n\nPreserve approved fall and current normal hands; transfer fitted arrow and review complete native views.\n\nAgent: Sol (ChatGPT Codex)\n')
