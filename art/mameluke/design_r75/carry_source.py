"""Read exact native complete-action arm phases without editing donors."""
from pathlib import Path
import json,hashlib
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());rows=[]
src=I['sources']['native_lance_thrust_reference'];bpy.ops.wm.open_mainfile(filepath=src['scene']);s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42']
names=list(json.loads(rig['cataphract_arm_guard_setup'])['controls'].values())
for f in [1,11,21,31,41,51,61,71,91,101]:
 s.frame_set(f);bpy.context.view_layer.update();axis=lance.matrix_world.to_3x3()@Vector((0,0,1));axis.normalize()
 row={'frame':f,'axis_world':list(axis),'palm_world':list(lance.matrix_world@Vector((0,0,1.3333333333333333))),'basis':{n:[list(v) for v in rig.pose.bones[n].matrix_basis] for n in names},'control_deg':{n:[float(np.degrees(v)) for v in rig.pose.bones[n].rotation_euler] for n in names}}
 rows.append(row);print('## source carry phase',f,'axis',row['axis_world'],'palm',row['palm_world'],flush=True)
(H/'carry_source_samples.json').write_text(json.dumps({'source_sha256':src['sha256'],'rows':rows,'kind':'Existing locally adapted complete mounted thrust; candidate carriage reference only, not original human mocap'},indent=2))
with bpy.data.libraries.load('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/horse/Horse_Gaits.blend',link=False) as (a,b):print('## actual horse library actions',a.actions,flush=True)
