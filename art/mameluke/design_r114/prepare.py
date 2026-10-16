from pathlib import Path
import json,hashlib,shutil,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r114')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not (H/'TASK.json').exists();O.mkdir(parents=True,exist_ok=True);assert shutil.disk_usage(O).free>12_000_000_000
bank=json.loads((R/'art/border_rider/production/r164/inputs.json').read_bytes());sources=[a for a in bank['actions'] if a['relative_aim'] is not None and a['relative_aim']!=0];assert len(sources)==14
for row in sources:
    assert sha(R/row['candidate'])==row['candidate_sha256']
    for p,v in row['source_approvals'].items():assert sha(R/p)==v
approval={'verbatim':'Looks good. Get the remaining seven shooting directions ready for both armor types, standing and riding, and show me previews. Keep the lance on his back for the lance variants.','scope':'Shown R113 forward standing/riding carry on both outfits accepted; retain exact sources/media. Does not certify unseen aims, support finishing, independent clocks, export or game.','review_sha256':sha(H.parent/'design_r113/CURRENT_REVIEW.json'),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=H.parents[2],text=True).strip(),'installed':False}
(H.parent/'design_r113/AUTHOR_APPROVAL_2026-10-15.json').write_text(json.dumps(approval,indent=2)+'\n',encoding='utf8')
task={'request':approval['verbatim'],'scope':'Seven remaining relative shooting directions, scale/lamellar, standing/riding; both saber/lance loadouts, conditional lance on back. Preserve approved forward R113 and all existing artwork/hand shapes/source actions. Native previews before sprites/game.','sources':sources,'output':str(O),'source_commit':approval['source_commit'],'aims':['forward','front_right','right','rear_right','rear','rear_left','left','front_left'],'source_fps':30,'duration_seconds':4,'indices':sorted(set(range(0,121,3))|{25,55,62,70,119}),'estimated_outputs':'Four reusable equipped setups and14 action caches; complete native previews. Estimated<8GB before backup; free space verified>12GB.','installed':False,'author_review':'pending'}
(H/'TASK.json').write_text(json.dumps(task,indent=2)+'\n',encoding='utf8')
with (R/'WORK_LOG.md').open('a',encoding='utf8') as f:f.write('\n2026-10-15 Sol CLAIM Mameluke R114: author approves shown R113 and requests remaining seven relative bow aims on both outfits standing/riding, with back lance on lance loadouts. Own private art/mameluke/design_r114 and CodexArt/design_r114; frozen R160/R162 selected donors via R164. Original forward source/media, body/fists/materials and approved banks preserved. Native reviewed previews only; no runtime/sprites/install/game/desktop/Downloads writes.\n')
print('Frozen14 donor actions and scoped R113 approval.')
