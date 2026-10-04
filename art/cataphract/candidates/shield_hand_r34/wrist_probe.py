import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34';sys.path[:0]=[str(R/'art/tools')]
import gear_kit as gk
bpy.ops.wm.open_mainfile(filepath=str(OUT/'_work/cataphract_source_fist_r34.blend'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
report={'pose':{b:{'head':list(rig.pose.bones[b].head),'tail':list(rig.pose.bones[b].tail),'rest':list(map(list,rig.data.bones[b].matrix_local)),'posed':list(map(list,rig.pose.bones[b].matrix))} for b in ['upperarm_l','lowerarm_l','hand_l']},'regions':{}}
w=rig.matrix_world@rig.pose.bones['hand_l'].head;e=rig.matrix_world@rig.pose.bones['lowerarm_l'].head;axis=(w-e).normalized()
for name in ['Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Varangian_Bracers_Greaves_Boots_R2']:
 ob=bpy.data.objects[name];co,tri=gk.world_mesh(ob);names={g.index:g.name for g in ob.vertex_groups};groups={};signed={}
 for part in ['lowerarm_l','hand_l','index_01_l']:
  ids=[v.index for v in ob.data.vertices if any(names[g.group]==part and g.weight>.1 for g in v.groups)]
  groups[part]=len(ids)
  if ids and len(co)==len(ob.data.vertices):
   arr=np.array([Vector(co[i]-np.array(w)).dot(axis) for i in ids]);signed[part]=[float(arr.min()),float(arr.max())]
 report['regions'][name]={'vertices':len(ob.data.vertices),'counts':groups,'axial_bounds_from_wrist_m':signed}
(OUT/'wrist_probe.json').write_text(json.dumps(report,indent=2));print('## wrist regions',report['regions'],flush=True)
