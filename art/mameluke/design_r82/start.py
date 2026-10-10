from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
R=H.parents[2]; shared=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=H.parent/'design_r81'
S=json.loads((prior/'scene_receipt.json').read_text())
M=json.loads((prior/'wip_media_receipt.json').read_text())
assert sha(S['scene'])==S['scene_sha256']
for m in M['outputs']:assert sha(m['file'])==m['sha256']
approval=prior/'AUTHOR_MOTION_APPROVAL_2026-10-10.json'
assert not approval.exists()
approval.write_text(json.dumps(dict(author_quote='Good, next?',source_commit='0bd01c09',scene=S['scene'],scene_sha256=S['scene_sha256'],media=M['outputs'],scope='Shown representative lance walking motion only. The explicitly reported rear barding collision remains OPEN; no final equipment, other variants, export or game acceptance inferred.',motion_approved=True,equipment_gate='FAILED',installed=False),indent=2),encoding='utf-8')
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r82');out.mkdir(exist_ok=False)
B=json.loads((shared/'art/cataphract/review/fitted_walk_barding_r59/build_walk.json').read_text())
assert sha(B['scene'])==B['sha256']
(H/'intake.json').write_text(json.dumps(dict(source_scene=S['scene'],source_sha256=S['scene_sha256'],cloth_source=B['scene'],cloth_sha256=B['sha256'],output=str(out),allowed='Rear walking barding and its sewn lower trim only. Diagnose the failed common horse comparison before cloth transfer. Preserve entire R81 horse and rider movement, all materials and other kit. No export/install.',failed_baseline=str(prior/'saved_contacts.json'),remaining='Saber walk, complete variant/team-color gallery and Mameluke mounted-bow layer/gait verification remain open.'),indent=2),encoding='utf-8')
line='2026-10-10 Sol CLAIM R82 Mameluke rear walking barding correction in private shcde-mameluke-design. R81 walking motion approved by "Good, next?"; documented rear-leg collision still OPEN. Diagnose R59/R81 horse discrepancy, change only rear displayed walking cloth/trim; preserve native horse/rider pose and kit. No game, desktop or deployment. Saber slow walk and full appearance/team gallery plus mounted bow audit remain open.'
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (H.parent/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
print(line)
