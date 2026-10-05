import bpy,json,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
settings=json.loads((H/'physics_settings.json').read_text());raw=np.load(W/'native_physics_raw.npz');source=np.load(W/'capture.npz')
bpy.ops.wm.open_mainfile(filepath=str(W/'Native_Physics_Setup_R50.blend'))
out={}
for name,info in settings['garments'].items():
 ob=bpy.data.objects['R50_Physics_'+name];mod=next(m for m in ob.modifiers if m.type=='CLOTH');vg=ob.vertex_groups[mod.settings.vertex_group_mass]
 ids=[v.index for v in ob.data.vertices if any(g.group==vg.index and g.weight>.99 for g in v.groups)]
 ref=np.array([[list(v.co) for v in ob.data.shape_keys.key_blocks[f'Native_Walk_{i:02d}'].data] for i in range(32)]);ref=np.concatenate([ref,ref[:1]])
 error=np.linalg.norm(raw[name][:,ids]-ref[:,ids],axis=2)
 out[name]={'actual_pin_group':vg.name,'pins':len(ids),'max_error_mm':float(error.max()*1000),'target':'Actual fitted input sewing targets from Native_Walk keys (not uncorrected historical source)','worst_frame':int(np.unravel_index(error.argmax(),error.shape)[0]),'basis_shape_error_mm':float(np.linalg.norm(np.array([list(v.co) for v in ob.data.shape_keys.key_blocks['Basis'].data])[ids]-ref[0,ids],axis=1).max()*1000),'dynamic_mesh':mod.settings.use_dynamic_mesh}
(H/'pin_audit.json').write_text(json.dumps(out,indent=2));print('## pin audit',json.dumps(out),flush=True)
