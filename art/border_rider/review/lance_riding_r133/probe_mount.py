import bpy,json,sys,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(O));from build import co
rows={}
for label,p in [('source',R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'),('native',O/'_work/Border_Rider_Lance_Ready_Gallop_R133_Native.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;sc.frame_set(sc.frame_start);bpy.context.view_layer.update()
 rows[label]={}
 for o in sc.objects:
  if o.type=='MESH' and not o.hide_render and ('Case' in o.name or 'Cased' in o.name or 'Kenchoo_Body' in o.name):
   a=co(o);rows[label][o.name]={'min':a.min(0).tolist(),'max':a.max(0).tolist(),'matrix':list(map(list,o.matrix_world))}
 for n in ('AnimalArmature','R133_Bow_Saddle_Mount'):
  o=bpy.data.objects.get(n)
  if o:rows[label][n]={'world':list(map(list,o.matrix_world)),'torso':list(map(list,o.matrix_world@o.pose.bones['Torso2'].matrix)) if o.type=='ARMATURE' else None}
(O/'mount_probe.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
