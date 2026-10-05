"""Make a separate correction case; never overwrite R50 evidence."""
from pathlib import Path
import shutil, json, hashlib
H=Path(__file__).resolve().parent
OLD=H.parent/'heavy_walk_r50'
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')
W.mkdir(parents=True,exist_ok=True);(W/'review').mkdir(exist_ok=True)
for name in ['driver.py','colors.py','render.py','build_preview.py','verify_preview.py','audit.py','close_cycle.py','compose.py','receipt.py']:
    text=(OLD/name).read_text()
    text=text.replace('heavy_walk_r50','quiet_cloak_r51').replace('Heavy_Walk_R50','Quiet_Cloak_R51')
    if name=='receipt.py':
        text=text.replace('Hash completed R50 artifacts','Hash completed R51 artifacts')
        text=text.replace("p.endswith('.gif')]) == 4", "p.endswith('.gif')]) >= 4")
        text=text.replace("'seam_edit': closure,", "'seam_edit': closure,\n        'secondary_motion_comparison': read('motion_comparison.json'),\n        'plume_closeup': read('plume_close_manifest.json'),")
    (H/name).write_text(text)
capture=json.loads((OLD/'capture_receipt.json').read_text(encoding='utf-8'))
capture={k:capture[k] for k in ['source','donor','donor_sha256','gait_recipe_sha256','samples','fps','period_seconds','physics_cache_root']}
capture['complete_topology_receipt']='art/cataphract/review/heavy_walk_r50/capture_receipt.json'
(H/'capture_receipt.json').write_text(json.dumps(capture,indent=2)+'\n',encoding='utf-8')
shutil.copy2(OLD/'.gitignore',H/'.gitignore')
previous=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
shutil.copy2(previous/'physics_input.npz',W/'physics_input.npz')
for name in ['team_before.png','team_after.png']:
    shutil.copy2(previous/'review'/name,W/'review'/name)
case={'source_review':'art/cataphract/review/heavy_walk_r50/README.md',
      'requests':['Reduce cloak wiggle','Stronger, slower visible plume wind response'],
      'allowed_changes':['Native cloak/plume cloth settings and constant wind with separate weights','Explicit temporal damping of stable baked cloak physics'],
      'protected':['Barding loop coordinates','Native rider/horse gait','Grips and original fists','Current materials and deeper team colors'],
      'source_hashes':{name:hashlib.sha256((previous/name).read_bytes()).hexdigest() for name in ['Native_Physics_Setup_R50.blend','native_physics_raw.npz','native_physics_loop.npz']},
      'status':'PROPOSED; offline secondary-motion correction, author review pending'}
(H/'case.json').write_text(json.dumps(case,indent=2))
print('R51 correction case prepared')
