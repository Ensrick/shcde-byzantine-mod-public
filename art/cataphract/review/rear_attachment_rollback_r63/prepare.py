"""Restore the earlier rear loop in separate archives, never write either source scene."""
import bpy, numpy as np, json, sys, shutil
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common_r57 as C
C.W.mkdir(parents=True,exist_ok=True)
old=C.W.parent/'heavy_walk_r50';original=C.W.parent/'fitted_walk_barding_r59'
source=C.GAITS['walk'];assert C.sha(source['preview'])==source['preview_sha256']
recipe=json.loads((C.REPO/'art/cataphract/review/heavy_walk_r50/physics_settings.json').read_text(encoding='utf-8'))
earlier=np.load(old/'native_physics_loop.npz');current=np.load(original/'native_physics_loop_walk.npz')
assert C.sha(old/'native_physics_loop.npz')==json.loads((C.REPO/'art/cataphract/review/heavy_walk_r50/loop_closure.json').read_text(encoding='utf-8'))['loop_sha256']
values={n:current[n].copy() for n in C.ARMOR};values[C.ARMOR[1]]=earlier[C.ARMOR[1]].copy()
np.savez_compressed(C.W/'native_physics_loop_walk.npz',**values)
shutil.copy2(original/'native_physics_loop_walk.npz',C.W/'previous_loop.npz')
shutil.copy2(original/'cloth_loop.npz',C.W/'cloth_loop.npz');shutil.copy2(original/'poll_fix.npz',C.W/'poll_fix.npz')
parts={k:v for k,v in np.load(original/'partition_walk.npz').items()}
bpy.ops.wm.open_mainfile(filepath=str(old/'Native_Physics_Setup_R50.blend'))
ob=bpy.data.objects[C.PHYS[C.ARMOR[1]]];g=ob.vertex_groups['R50_Upper_Sewn_Attachment']
mask=np.array([any(x.group==g.index and x.weight>=.99 for x in v.groups) for v in ob.data.vertices])
assert mask.sum()==recipe['garments'][C.ARMOR[1]]['pinned_vertices']
previous=parts['rigid_R7'];parts['rigid_R7']=mask
np.savez_compressed(C.W/'partition_walk.npz',**parts)
report={'original_r59_pins':int(previous.sum()),'restored_r50_pins':int(mask.sum()),'released_vertices':int((previous&~mask).sum()),'restored_extra_pins':int((mask&~previous).sum()),'rear_loop_restored_exact':True,'earlier_loop_sha256':C.sha(old/'native_physics_loop.npz'),'cape_retained':True}
(H/'restoration.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## restoration',json.dumps(report),flush=True)
