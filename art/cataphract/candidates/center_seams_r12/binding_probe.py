import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12';sys.path[:0]=[str(R/'art/tools')]
import gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));rig=bpy.data.objects['AnimalArmature'];names=['Cataphract_R7_Hind_Quarter_Armor','Cataphract_R10_Hind_Leather_Hem','Cataphract_R12_Leather_Tail_Parting_Edges','Kenchoo_Barding_Collider'];base={};out=[]
for n in names:
 co,tr=gk.world_mesh(bpy.data.objects[n]);inv=rig.matrix_world.inverted();base[n]=np.array([list(inv@Vector(p)) for p in co])
for f in [0,3,7]:
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-f)*45);bpy.context.view_layer.update();inv=rig.matrix_world.inverted();d={}
 for n,p in base.items():
  co,tr=gk.world_mesh(bpy.data.objects[n]);q=np.array([list(inv@Vector(v)) for v in co]);used=np.unique(tr);delta=np.linalg.norm(q-p,axis=1)
  d[n]={'all_max':float(delta.max()),'used_max':float(delta[used].max()),'largest_indices':np.argsort(delta)[-8:].tolist()}
 out.append({'facing':f,'drifts':d})
source=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];arm=next(m for m in source.modifiers if m.type=='ARMATURE')
record={'views':out,'source_armature_preserve_volume':arm.use_deform_preserve_volume,'source_native_groups':[g.name for g in source.vertex_groups if g.name in rig.data.bones]};(OUT/'binding_probe.json').write_text(json.dumps(record,indent=2));print('## binding probe',json.dumps(record),flush=True)
