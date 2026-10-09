"""Bind the author's shown R71 verdict; never rewrite proposal receipts."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;B=H.parent/'design_r71'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((B/'scene_receipt.json').read_text());M=json.loads((B/'media_receipt.json').read_text())
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
p=B/'AUTHOR_APPROVAL_2026-10-09.json';assert not p.exists()
p.write_text(json.dumps({'date':'2026-10-09','author_quote':'Excellent! Next',
 'status':'AUTHOR APPROVED shown native R71 arrow saber/shield death','source_commit':'47c5089f',
 'scene':S['scene'],'scene_sha256':S['sha256'],'preview':M['gif'],'preview_sha256':M['gif_sha256'],
 'scope':'Shown original-sized horse-front-flank arrow, complete approved saber/shield fall and corpse hold in three native views.',
 'not_inferred':'Lance loadout, other finishes, sprite export, runtime or in-game acceptance.'},indent=2),encoding='utf-8')
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:
 f.write('\n2026-10-09 CLAIM: Sol Mameluke R72 ordinary lance death, private shcde-mameluke-design. Author approves shown R71 arrow death: Excellent! Next. Exact approval recorded without changing historical receipts. Own R72 and Mameluke evidence only. Preserve approved R70/R71 sources, original fists/native guards/body/materials/cloth; current corrected lance sleeve and trim-matched stowed saber. New native release/settle checks and three-view review on C only; no sprites/runtime/install/game/desktop.\n')
print('Recorded R71 approval and scoped R72 claim')
