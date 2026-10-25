"""Record the author's displayed R2 climb verdict without rewriting preparation."""
import datetime
import json
import subprocess
import sys
from pathlib import Path
from refresh import R, H, BASE, EXPECTED, sha
sys.path.insert(0, str(R / 'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit

prepared = H / 'REVIEW_RECEIPT.json'
x = json.loads(prepared.read_text())
assert x['candidate_sha256'] == EXPECTED == sha(x['candidate'])
assert sha(BASE / 'REVIEW_RECEIPT.json') == x['original_receipt_sha256']
for key in ['refresh_helpers', 'source_checks', 'media']:
    for path, digest in x[key].items():
        p = Path(path)
        assert sha(p if p.is_absolute() else R / p) == digest, path
assert sha(H / 'VISUAL_REVIEW.json') == x['visual_review_sha256']
quote = "That's good! What's next?"
next_action = 'One-handed axe walk: preserve the liked body motion and carry, apply the corrected normal left fist/forearm shield support and clearance, then inspect the complete walk loop from multiple angles.'
approval = dict(
    recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    author_date='2026-10-25 America/Chicago', author_quote=quote,
    state='3D-APPROVED_DISPLAYED_COMPLETE_AXE_SHIELD_CLIMB_R2',
    candidate=x['candidate'], candidate_sha256=EXPECTED,
    prepared_receipt_sha256=sha(prepared), original_receipt_sha256=x['original_receipt_sha256'],
    verified_unchanged=dict(media=len(x['media']), refresh_helpers=len(x['refresh_helpers']), source_check_files=len(x['source_checks'])),
    videos=x['videos'], scope=[
        'Displayed complete climb with axe on the right hip, head/cutting edge forward along the body, fitted belt loop, back shield and retained R25/R1 body/cloak.',
        'Displayed30-degree lean, visible ascent and absence of a ground shadow; existing normal hands/fingers retained.',
        '3D displayed motion/carry approval; source contact/cloth and transition limitations remain documented.'
    ], still_open=['Shared one-handed walk/shield and garment/transition fitting.', 'Remaining Danish greataxe climb review.', 'Complete-unit sprite export, native routing, installation and author in-game acceptance.'],
    approved_displayed_axe_required_motions=8, next_action=next_action,
    source_limits=x['limits'], deployment='None')
output = H / 'AUTHOR_APPROVAL_2026-10-25.json'
assert not output.exists()
output.write_text(json.dumps(approval, indent=2) + '\n', encoding='utf-8')

def head(path):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path], text=True, encoding='utf-8')
def line(path, prefix):
    found = [s for s in head(path).splitlines() if s.startswith(prefix)]
    assert len(found) == 1, (path, prefix)
    return found[0]

cp = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
old = line(cp, '| 9 | Ladder climb |')
new = old.replace('PROPOSED complete corrected preview; author pending.', 'Displayed complete climb/carry 3D-APPROVED2026-10-25: "' + quote + '". [Exact verdict](review_tools/axe_ladder_climb_r2_refresh_20261025/AUTHOR_APPROVAL_2026-10-25.json).', 1)
new = new.replace('Author verdict on corrected carry/climb; shared walk/shield fitting follows.', 'Freeze exact approved R2 climb; one-handed axe walk/shield fitting next.', 1)
assert new != old
changes = [[old, new]]
for row in head(cp).splitlines():
    if row.startswith('| ') and 'ladder climb next' in row:
        changes.append([row, row.replace('ladder climb next', 'ladder climb approved; shared walk/shield fitting next')])
summary = line(cp, 'approvals: 7 of 9 displayed required motions ')
new_summary = summary.replace('7 of 9', '8 of 9', 1).replace('melee death R1 and arrow death R1;', 'melee death R1, arrow death R1 and ladder climb R2;', 1)
new_summary = new_summary.replace('[Latest exact verdict](review_tools/axe_arrow_death_r1/AUTHOR_APPROVAL_2026-10-15.json)', '[Latest exact verdict](review_tools/axe_ladder_climb_r2_refresh_20261025/AUTHOR_APPROVAL_2026-10-25.json)')
new_summary = new_summary.replace('Shared walk/shield fitting, ladder climb, export/install', 'Shared walk/shield fitting, export/install')
assert new_summary != summary
changes.append([summary, new_summary])

bp = 'PROJECT_WORK_ITEMS.json'
lines = head(bp).splitlines()
i = next(i for i,s in enumerate(lines) if '"id": "U-VAR-02"' in s)
j = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith('"evidence":'))
before = lines[j]
value = json.loads('{' + before.strip().rstrip(',') + '}')['evidence']
value += (' October25 author verdict: "' + quote + '" approves displayed complete axe/shield ladder climb R2 with right-hip forward axe carry, exact candidate' + EXPECTED + '. Refreshed preview candidate, all36 media files, frozen helper/check pins and three complete clips verified unchanged. Separate author receipt art/varangian/review_tools/axe_ladder_climb_r2_refresh_20261025/AUTHOR_APPROVAL_2026-10-25.json; historical pending preparation receipts preserved. Axe8/9 and sword9/9 displayed required motions approved. Next shared one-handed axe walk/shield fitting; Danish greataxe climb and complete-unit physical fitting/export/install/runtime/in-game acceptance remain open.')
after = before[:len(before)-len(before.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','

claim = line('WORK_LOG.md', '2026-10-25 Sol CLAIM axe climb R2 approval:')
done = '2026-10-25 Sol COMPLETE/RELEASE axe climb R2 approval: author "' + quote + '"; exact' + EXPECTED + ' and refreshed media/helpers/checks reverified unchanged. Separate author receipt preserved beside frozen pending preparation. Axe8/9, sword9/9 displayed motions approved; next shared one-handed axe walk/shield fitting, then remaining Danish greataxe climb. No model/render/export/install/runtime/game change or complete-unit acceptance inferred.'
ap = '| 2026-10-25 | Sol, author verdict on axe climb R2 | 3D-APPROVED displayed complete climb/carry: "' + quote + '" | Right-hip axe with forward head, retained body/normal hands/cloak/back shield, leaning visible ascent and no ground shadow | [Exact author receipt](review_tools/axe_ladder_climb_r2_refresh_20261025/AUTHOR_APPROVAL_2026-10-25.json) | Axe8/9, sword9/9 displayed motions approved; shared walk/fitting, greataxe climb and complete-unit export/install/game acceptance remain open |'
commit(R, {'whole':[output.relative_to(R).as_posix(), (H/'record_approval.py').relative_to(R).as_posix()],
           'rows':[{'path':cp, 'text':'', 'replace':changes},
                   {'path':'art/varangian/APPROVALS.md', 'after':None, 'text':ap},
                   {'path':bp, 'text':'', 'replace':[[before,after]]},
                   {'path':'WORK_LOG.md', 'text':'', 'replace':[[claim,claim.replace(' Sol CLAIM ', ' Sol RELEASED CLAIM ', 1)]]},
                   {'path':'WORK_LOG.md', 'after':None, 'text':done}]},
       'record(varangian): approve displayed axe climb R2\n\nAuthor: "' + quote + '". Retain physical fitting and complete-unit acceptance limits.\n\nAgent: Sol (ChatGPT Codex)\n')
