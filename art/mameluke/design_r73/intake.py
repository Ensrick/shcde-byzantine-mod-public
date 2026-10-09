"""Record the shown R72 verdict and freeze both accepted native sources."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources={}
for n in ['design_r72','design_r71']:
 S=json.loads((P/n/'scene_receipt.json').read_text());M=json.loads((P/n/'media_receipt.json').read_text())
 assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
 sources[n]={'scene':S['scene'],'sha256':S['sha256'],'preview':M['gif'],'preview_sha256':M['gif_sha256']}
approval=P/'design_r72/AUTHOR_APPROVAL_2026-10-09.json'
assert not approval.exists()
approval.write_text(json.dumps({'date':'2026-10-09','author_quote':"Excellent! What's next?",'subsequent_author_request':'Do it','source_commit':'ca8545e17d8ca671c97d4a6da6c6a0960af56431','status':'AUTHOR APPROVED shown R72 ordinary lance/Seljuk-shield death','scope':'Shown complete native three-angle lance death and corpse hold only; next lance arrow variant requested.',**sources['design_r72'],'not_inferred':'Other variants, sprite export, runtime installation and in-game acceptance.'},indent=2),encoding='utf-8')
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r73');out.mkdir(parents=True,exist_ok=True)
I={'author_request':'Do it','source':sources['design_r72']['scene'],'source_sha256':sources['design_r72']['sha256'],'source_approval':'../design_r72/AUTHOR_APPROVAL_2026-10-09.json','arrow_source':sources['design_r71']['scene'],'arrow_source_sha256':sources['design_r71']['sha256'],'arrow_approval':'../design_r71/AUTHOR_APPROVAL_2026-10-09.json','output':str(out),'sources':sources,'frames':[1,233],'fps':40,'hold_from':193,'allowed_changes':'Append only the approved R71 original-sized horse-front-flank arrow with its exact raw geometry/materials and quarter-key attachment. Keep approved R72 entire equipped action and existing raw assets unchanged; no resimulation or fit edits.','provenance':'Original Quaternius CC0 horse Death foundation; mounted rider fit/prop dynamics are local adaptations, not mounted-human mocap.'}
(H/'intake.json').write_text(json.dumps(I,indent=2),encoding='utf-8')
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 CLAIM Sol: Mameluke R73 lance-arrow death in private shcde-mameluke-design. Author approves shown R72: Excellent! What\'s next? and requests next lance arrow: Do it. Preserve exact approved R72 equipped fall and approved R71 arrow; append only arrow. Own R73/R72 approval and X-MAMELUKE-01 evidence; C outputs, native multi-angle review first, no game/desktop/sprites/runtime/install.\n')
print('Frozen approved R72 lance fall and R71 arrow; scoped R73 claim recorded')
