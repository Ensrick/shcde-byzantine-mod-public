"""Same actual saved prop-surface hold check on rejected and current scene."""
from pathlib import Path
import bpy,json,sys,hashlib,numpy as np
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');sys.path.insert(0,str(H))
from cache_display import coords
out={}
for label,file,receipt in [('rejected',W/'trial_lance_roll'/'Cataphract_Ordinary_Death_R68_Preview.blend','scene_receipt_lance_roll_rejected.json'),('current',W/'Cataphract_Ordinary_Death_R68_Preview.blend','scene_receipt.json')]:
 sha=json.loads((H/receipt).read_text())['sha256'];assert hashlib.sha256(file.read_bytes()).hexdigest()==sha
 bpy.ops.wm.open_mainfile(filepath=str(file));scene=bpy.context.scene;rows=[];first=None
 for f in np.arange(153,193.5,.5):
  scene.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();q=coords(bpy.data.objects['Cataphract_Lance'])
  if first is None:first=q
  rows.append({'frame':float(f),'surface_hold_departure_m':float(np.abs(q-first).max())})
 worst=max(r['surface_hold_departure_m'] for r in rows);out[label]={'scene_sha256':sha,'samples':81,'worst_surface_departure_m':worst,'hold_below_20_micrometers':worst<2e-5,'checks':rows}
assert not out['rejected']['hold_below_20_micrometers'] and out['current']['hold_below_20_micrometers'],out
(H/'hold_regression.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('## actual prop hold RED -> GREEN',{k:v['worst_surface_departure_m'] for k,v in out.items()},flush=True)
