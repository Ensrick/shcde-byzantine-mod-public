"""Prepare a private-index commit limited to the Hoplite approval fields."""
from pathlib import Path
H=Path(__file__).resolve().parent
t=(H.parent/'commit_review.py').read_text(encoding='utf-8')
def swap(old,new):
 global t
 assert old in t,old
 t=t.replace(old,new)
swap('ROOT = H.parents[3]','ROOT = H.parents[4]')
swap("shared = [authority_path, 'PROJECT_WORK_ITEMS.json', 'WORK_LOG.md', 'ISSUES.md', 'DESIGN.md', 'art/shared_motions/catalog.json', 'art/shared_motions/HUMAN_MOTION_HANDOFF.md', 'art/shared_motions/README.md']", "shared = [authority_path, 'PROJECT_WORK_ITEMS.json', 'WORK_LOG.md', 'ISSUES.md', 'DESIGN.md', 'art/hoplite/APPROVALS.md']")
swap("render_dirs = [ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out'/name for name in ('r49_shield_keys','r49_shield_keys_b','r49_shield_loop')]",'render_dirs = []')
swap("{'latest_request','manifest'","{'dig_motion_status','latest_request','manifest'")
swap('2026-10-09 Sol Hoplite R49 CLAIM:','2026-10-10 Sol Hoplite R49 approval CLAIM:')
swap('2026-10-09 Sol Hoplite R49 RESULT:','2026-10-10 Sol Hoplite R49 approval RESULT:')
swap("        item['evidence'] = dig['evidence']", "        item['evidence'] = dig['evidence']\n        item['acceptance'] = dig['acceptance']")
swap('2026-10-09 Hoplite R49 scope direction:','2026-10-10 Hoplite R49 approval direction:')
swap('    lines = base.splitlines(keepends=True)', "    if path == 'art/hoplite/APPROVALS.md':\n        line = next(x for x in (ROOT/path).read_bytes().splitlines() if x.startswith(b'2026-10-10 Hoplite R49 EQUIPPED 3D APPROVED:'))\n        return base if line in base.splitlines() else base+b'\\n'+line+b'\\n'\n    lines = base.splitlines(keepends=True)")
swap("'Show close Hoplite back shield and record unit-owner scope'", "'record(hoplite): approve equipped digging and audit installation', '-m', 'R49 close preview, baseline597c724cc7a7d5a79e25358dba3ca81268be6c76. Author: It is good. Exact approved motion/shield unchanged; read-only installed dig atlas remains B4. No game writes.\\n\\nAgent: Sol (ChatGPT Codex)'")
swap('commit: Hoplite R49 back shield visibility review','commit: Hoplite equipped approval and installation audit')
(H/'commit.py').write_text(t,encoding='utf-8')
print('Prepared scoped approval commit helper')
