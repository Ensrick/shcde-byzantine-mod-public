import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,cc,ec
m=Motion();rest=m.sample('FS_Relaxed_Idle_Downward_R2','FS_Relaxed_Idle_Downward_R2_Prop',1);rows=[]
for f in (1,9,17,25,33):
 ac.play(m.rig,bpy.data.actions['FS_Approved_Carry_Walk_R18']);m.prop.animation_data_clear();m.prop.matrix_basis=rest['basis'];m.scene.frame_set(f);bpy.context.view_layer.update()
 rows.append({'frame':f,'grips':cc.measurements(m.rig,m.prop),'contacts':ec.contacts(cc,m.prop)})
(HERE/'walk_mount_check.json').write_text(json.dumps({'mount':'Exact current downward-rest local hand mount; not R10 world matrix','samples':rows},indent=2));print(json.dumps(rows),flush=True)
