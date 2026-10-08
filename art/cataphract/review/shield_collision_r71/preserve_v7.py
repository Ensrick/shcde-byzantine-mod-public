from intake import *
import shutil
for shape in ['round','teardrop']:
 for suffix in ['_candidate_raw.npz']:
  p=W/(shape+suffix)
  if p.exists():shutil.copy2(p,W/(shape+'_v7'+suffix))
 for suffix in ['_candidate_recipe.json','_saved_checks.json','_scene_receipt.json']:
  p=H/(shape+suffix)
  if p.exists():
   d=json.loads(p.read_text(encoding='utf-8'))
   if 'scene' in d:
    old=Path(d['scene']);dest=old.with_name(old.stem+'_rejected_v7.blend');shutil.copy2(old,dest);d['scene']=str(dest)
   (H/(shape+'_v7'+suffix)).write_text(json.dumps(d,indent=2),encoding='utf-8')
