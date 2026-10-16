from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r116')
assert not (H/'TASK.json').exists();O.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
request='They looked fine to me. So continue with 1 2 and 3'
task={'request':request,'scope':['Independent horse/shot clock and native layer proof on approved R115 shooting equipment.','Current-outfit adoption of approved ordinary/arrow death and saber/lance cheer.','Native armor/trim/team/solid-horse variant review.'],'appearance_decision':'Author accepts shown cuff/underarm fit as seen; do not repair it as an unrequested prerequisite. Preserve existing observations as history, not a reason to redo the approved appearance.','operation':'Scripts/CLIs/APIs/file verification and headless Blender only. User reviews GUIs; no CUA, desktop or UI automation.','output':str(O),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=H.parents[2],text=True).strip(),'sources':{str(p):sha(p) for p in [H.parent/'design_r115/CURRENT_REVIEW.json',H.parent/'design_r115/AUTHOR_APPROVAL_2026-10-15.json',H.parent/'design_r111/CURRENT_REVIEW.json',H.parent/'design_r108/CURRENT_REVIEW.json',H.parent/'appearances/approved.json']},'author_review':'pending','installed':False}
(H/'TASK.json').write_text(json.dumps(task,indent=2)+'\n')
with (R/'WORK_LOG.md').open('a',encoding='utf8') as f:f.write('\n2026-10-15 Sol CLAIM Mameluke R116-R118: author accepts visible fit and requests independent riding/shooting clocks/layer proof, current-outfit deaths/cheers and full variant gallery. Own private art/mameluke/design_r116 through r118, CodexArt outputs and X-MAMELUKE-01 evidence. Preserve approved sources/fists/body/appearance; no optional cuff/underarm repair. Headless scripted operation only; no UI/desktop/game/sprite installation.\n')
print('Accepted-fit decision and three requested work stages frozen.')
