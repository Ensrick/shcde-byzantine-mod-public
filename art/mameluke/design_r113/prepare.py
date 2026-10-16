"""Freeze the author-directed Border Rider shooting/carry adoption."""
from pathlib import Path
import json, hashlib, subprocess
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r113')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not (H/'TASK.json').exists()
O.mkdir(parents=True,exist_ok=True)
bank=json.loads((R/'art/border_rider/production/r164/inputs.json').read_bytes())
rows=[a for a in bank['actions'] if a['id'] in ['standing_aim_0','moving_aim_0']]
assert len(rows)==2
for row in rows:
    assert sha(R/row['candidate'])==row['candidate_sha256']
    for p,h in row['source_approvals'].items():assert sha(R/p)==h
task={'request':"I don't know, that looks good to me. Are you suing the bOrder rider bow animations? We need the Border Rider spear on back positions and shooting",'scope':'Adopt selected current Border Rider forward standing/moving shot and saddle-supported carried spear onto current Mameluke outfits. Preserve original source motion and current art; complete native previews before further directions/export.','sources':rows,'previous_review':str(H.parent/'design_r112/CURRENT_REVIEW.json'),'previous_source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=H.parents[2],text=True).strip(),'output':str(O),'installed':False,'author_review':'pending'}
(H/'TASK.json').write_text(json.dumps(task,indent=2)+'\n',encoding='utf8')
(H.parent/'design_r112/AUTHOR_APPROVAL_2026-10-15.json').write_text(json.dumps({'verbatim':task['request'],'scope':'Shown forward R112 native motion/appearance accepted as seen. Author requests latest Border Rider carry/shooting adoption next. Does not certify unseen aims, geometric clearance, export or game.','review':str(H.parent/'design_r112/CURRENT_REVIEW.json'),'review_sha256':sha(H.parent/'design_r112/CURRENT_REVIEW.json'),'known_fit_observations_retained':True,'installed':False},indent=2)+'\n',encoding='utf8')
with (R/'WORK_LOG.md').open('a',encoding='utf8') as f:f.write('\n2026-10-15 Sol CLAIM Mameluke R113: author accepts shown R112 and requests current Border Rider shooting and spear-on-back positions. Own private art/mameluke/design_r113 and CodexArt/design_r113; shared read-only Border Rider R157C/R161 sources frozen through R164 approvals. Preserve current Mameluke appearance, original fists and approved actions; forward standing/riding native proof first. No sprites/runtime/install/game/desktop or other-owner writes.\n')
print('Frozen two selected current shooting sources and scoped R112 verdict.')
