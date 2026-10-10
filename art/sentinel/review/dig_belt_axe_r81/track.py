"""Own exact evidence rows only; preserve other sessions' ledger changes."""
import json, subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
OUT=Path('C:/Users/danjo/source/repos/_codex_review_outputs/sentinel_dig_belt_axe_r81')
data=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes())
parent=next(p for p in data['deliverables'] if p['id']=='U-SEN')
item=next(i for i in parent['items'] if i['id']=='U-SEN-03')
old=item['evidence']
new='R81 OPEN after author report on2026-10-10: belt axe does not move with digging. Actual installed0.1.60.3 art/DLL/config/log captured; R79 belt axe parented to static turntable, reproduced up to29.8cm belt-pivot drift. Body/shield approvals retained separately. Isolated belt-axe correction and saved full-motion/contact review underway; no game changes. Current incident: art/sentinel/review/dig_belt_axe_r81/INCIDENT.md. Historical R80 receipt: art/sentinel/game_ready_r80/install_receipt.json.'
spec={'whole':[str(p.relative_to(ROOT)).replace('\\','/') for p in H.glob('*.py')],
      'rows':[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old,new]]},
              {'path':'ISSUES.md','text':'','replace':[[old,new]]},
              {'path':'art/sentinel/ANIMATION_CHECKLIST.md','text':'2026-10-10 R81 OPEN: author reports installed R80 dig belt axe detached. Preserve R79 body/shield approval, reopen equipped dig/fill attachment acceptance. Frozen baseline is static-turntable axe; candidate and complete review pending. See review/dig_belt_axe_r81/INCIDENT.md.','after':None}]}
(OUT/'track_spec.json').write_text(json.dumps(spec));(OUT/'track_message.txt').write_text('Track detached Sentinel dig belt axe without changing prior approvals')
subprocess.run(['C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe','tools/git/rowcommit.py','.',str(OUT/'track_spec.json'),str(OUT/'track_message.txt')],cwd=ROOT,check=True)
