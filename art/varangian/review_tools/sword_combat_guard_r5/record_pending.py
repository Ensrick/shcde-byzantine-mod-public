"""Commit this proposal and exact owned ledger rows without sweeping other work."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
x = json.loads((H / 'REVIEW_RECEIPT.json').read_text())
assert x['state'] == 'PROPOSED_COMPLETE_COMBAT_READY_GUARD_AUTHOR_PENDING'
assert x['native_inspected_frames'] == 270 and x['native_guard_tests'] == 35


def head(path):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path], text=True, encoding='utf-8')


def only(path, prefix):
    matches = [line for line in head(path).splitlines() if line.startswith(prefix)]
    assert len(matches) == 1, (path, prefix)
    return matches[0]


checklist = 'art/varangian/CHECKLIST_SWORD_SHIELD.md'
old_idle = only(checklist, '| 2 | Idle |')
new_idle = '| 2 | Idle | B3 guard with breathing | Original E fist/shield fitting and R4 B/R5 gesture/rear cloak approvals retained. Horizontal R1 G, point-up R2 A and guarded R3 B REJECTED. R4 C retained as improved elbow/hand checkpoint; author requested combat-ready revision. [Combat guard R5 A](review_tools/sword_combat_guard_r5/README.md): sword points farther forward, braced staggered feet and slight body lean using native bounded controls; original wrists/fingers/grips and geometry retained.35 native guard tests,181 saved half-frame checks,270 game/quarter/side frames across24 banks and5 stills self-inspected | Combat guard PROPOSED author pending;8/9 other complete-action approvals retained | Author full combat guard verdict; other loadouts separate | [ ] |'
board = 'PROJECT_WORK_ITEMS.json'
lines = head(board).splitlines()
index = next(i for i, line in enumerate(lines) if '"id": "U-VAR-01"' in line)
old_evidence = next(line for line in lines[index + 1:] if line.strip().startswith('"evidence":'))
value = json.loads('{' + old_evidence.strip().rstrip(',') + '}')['evidence']
value += (
    ' October13 combat guard R5 A PROPOSED author pending: author called R4 C "Better" and requested sword pointing farther out and combat-ready stance like Vanguard. '
    'Exact approved Vanguard R48 front/side and original CC0 Quaternius Sword_Idle at three sparse phases/five views inspected as body references; no donor wrist copying/direct retarget or full donor-motion claim. '
    'Candidate ' + x['candidate_sha256'] + '; original R4 C and all285 pinned receipt files verified unchanged. '
    'Blade64..68deg above horizontal, elbow about80deg; source local wrists/fingers/fists/grips and geometry retained. Feet60mm wider total with left120mm forward/right60mm back; hips35mm lower/25mm forward and body6deg lean via existing native hip/knee/ankle controls with source flat foot orientation/sole height. '
    'Arm/leg mechanical bounds unchanged; forward-pointing request supersedes old upright blade style only.35 actual saved-rig guard tests and181 half-frame source/hand/gear/contact/floor/foot/seam checks pass. '
    'All270 native frames/24 banks plus5 equipped/unobstructed stills self-inspected; three exact30fps six-second MP4s. Inherited fitted kinematic cloak and armpit key unchanged, no new cloth solve. '
    'Source and sampled surface inspection limits at art/varangian/review_tools/sword_combat_guard_r5/REVIEW_RECEIPT.json; no continuous-collision/clinical certificate or realtime video inspection claimed. '
    'Author full-action verdict pending,8/9 other approvals retained; no sprites/export/install/runtime/game/desktop and U-VAR-01 stays open.'
)
new_evidence = old_evidence[:len(old_evidence) - len(old_evidence.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','
claim = only('WORK_LOG.md', '2026-10-13 Sol CLAIM Varangian sword combat guard R5:')
release = (
    '2026-10-13 Sol COMPLETE/RELEASE Varangian sword combat guard R5 A: candidate ' + x['candidate_sha256'] + '; author-requested forward-pointing sword and combat-ready stance based on retained R4 C and inspected actual Vanguard R48/Quaternius references. '
    'Native guarded hip/knee/ankle fitting plants staggered wider feet, lowers hips and distributes6deg body lean; blade64..68deg, elbow about80deg. Original wrists/fingers/grips/geometry and mechanical bounds retained. '
    '35 native guard tests,181 saved poses,270 native game/quarter/side frames/24 banks and5 equipped/diagnostic stills self-inspected; three30fps six-second clips. All285 original R4 receipt files unchanged. '
    'Complete source/check/visual limits pinned in owned README/REVIEW_RECEIPT. PROPOSED author pending,8/9 other approvals retained; no sprites/export/install/runtime/game/desktop. Owned helpers and exact Idle/U-VAR-01/approval rows only.'
)
approval = '| 2026-10-13 | Sol, combat guard R5 A | R4 C improved checkpoint retained; combat-ready revision PROPOSED author pending,8/9 other complete actions retained | Author: Better, point sword farther out and stance like Vanguard. Wider stagger/bent knees/body lean, forward blade through unchanged guarded controls; original local hands/grips retained | [Combat guard review](review_tools/sword_combat_guard_r5/README.md), [receipt](review_tools/sword_combat_guard_r5/REVIEW_RECEIPT.json);35 native guard tests,181 poses,270 native frames/24 banks and5 stills self-inspected | All285 R4 receipt files unchanged; source/sampled-contact/kinematic-cloak limits disclosed. No full action approval/export/install/game acceptance |'
rows = [
    {'path': checklist, 'text': '', 'replace': [[old_idle, new_idle]]},
    {'path': board, 'text': '', 'replace': [[old_evidence, new_evidence]]},
    {'path': 'WORK_LOG.md', 'text': '', 'replace': [[claim, claim.replace(' Sol CLAIM ', ' Sol RELEASED CLAIM ', 1)]]},
    {'path': 'WORK_LOG.md', 'after': None, 'text': release},
    {'path': 'art/varangian/APPROVALS.md', 'after': None, 'text': approval},
]
whole = [p.relative_to(R).as_posix() for p in H.rglob('*') if p.is_file() and p.suffix in ['.py', '.md', '.json']]
temporary = Path(tempfile.mkdtemp(prefix='varangian-combat-guard-record-'))
(temporary / 'spec.json').write_text(json.dumps({'whole': whole, 'rows': rows}, indent=2), encoding='utf-8')
(temporary / 'message.txt').write_text('art: prepare combat-ready Varangian sword guard R5\n\nPoint the sword farther forward and brace the stance using bounded native controls; preserve original hands and source. Complete preview remains pending author review.\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
subprocess.run([sys.executable, str(R / 'tools/git/rowcommit.py'), str(R), str(temporary / 'spec.json'), str(temporary / 'message.txt')], check=True)
