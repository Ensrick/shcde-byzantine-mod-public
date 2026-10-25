"""Commit only this refreshed review and exact owned ledger rows."""
import json
import subprocess
import sys
from refresh import R, H, EXPECTED
sys.path.insert(0, str(R / 'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
x = json.loads((H / 'REVIEW_RECEIPT.json').read_text())
assert x['candidate_sha256'] == EXPECTED and not x['author_approved']
def head(path):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + path], text=True, encoding='utf-8')
claims = [line for line in head('WORK_LOG.md').splitlines() if line.startswith('2026-10-25 Sol CLAIM axe climb R2 preview refresh:')]
assert len(claims) == 1
checklist = 'art/varangian/CHECKLIST_ONE_HAND_AXE.md'
rows = [line for line in head(checklist).splitlines() if line.startswith('| 9 | Ladder climb |')]
assert len(rows) == 1
old = rows[0]
needle = '[Right-hip forward axe carry R2](review_tools/axe_ladder_climb_r2/README.md)'
assert old.count(needle) == 1
new = old.replace(needle, '[Right-hip forward axe carry R2; preview refreshed October25](review_tools/axe_ladder_climb_r2_refresh_20261025/README.md)', 1)
done = ('2026-10-25 Sol COMPLETE/RELEASE axe climb R2 preview refresh: exact unchanged candidate' + EXPECTED + '; frozen R2 helper/renderer/check hashes reverified. Three fresh complete145-frame30fps game/quarter/side clips and9 native closeups,435 frames in24 native banks self-inspected. Current media/evidence art/varangian/review_tools/axe_ladder_climb_r2_refresh_20261025/README.md. Raw frames removed after verified encoding; storage guards passed. Author verdict/approvals unchanged and pending; no model/motion/cloth/grip, export/install/runtime/game change.')
commit(R, {'whole':[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()],
           'rows':[{'path':checklist, 'text':'', 'replace':[[old,new]]},
                   {'path':'WORK_LOG.md', 'text':'', 'replace':[[claims[0],claims[0].replace(' Sol CLAIM ', ' Sol RELEASED CLAIM ', 1)]]},
                   {'path':'WORK_LOG.md', 'after':None, 'text':done}]},
       'art(varangian): refresh expired axe climb review\n\nSame frozen R2 scene; author review remains pending.\n\nAgent: Sol (ChatGPT Codex)\n')
