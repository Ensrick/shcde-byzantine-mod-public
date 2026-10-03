"""Read-only diagnosis of the actual rejected Cataphract arm/torso fit."""
import sys,json,os,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/right_arm_guard_r1'
OUT.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
torso=bpy.data.objects['Cataphract_Varangian_Torso_R1']
def info(ob):
 names={g.index:g.name for g in ob.vertex_groups}
 return {n:sum(any(names[g.group]==n and g.weight>.25 for g in v.groups) for v in ob.data.vertices) for n in names.values() if n in rig.data.bones}
data={'pid':os.getpid(),'source':bpy.data.filepath,'bones':{},'meshes':{}}
for n in ['pelvis','spine_01','spine_02','spine_03','clavicle_r','upperarm_r','lowerarm_r','hand_r','middle_01_r','index_01_r','pinky_01_r']:
 b=rig.pose.bones[n];rest=rig.data.bones[n]
 data['bones'][n]={'head':list(b.head),'tail':list(b.tail),'rest_head':list(rest.head_local),'rest_tail':list(rest.tail_local),'matrix':list(map(list,b.matrix)), 'basis':list(map(list,b.matrix_basis)), 'rest_matrix':list(map(list,rest.matrix_local))}
for ob in [torso,bpy.data.objects['Male_Peasant_Arms'],bpy.data.objects['Male_Peasant_Body']]:
 data['meshes'][ob.name]={'vertices':len(ob.data.vertices),'groups':info(ob),'modifiers':[(m.name,m.type,m.show_render) for m in ob.modifiers]}
(OUT/'diagnosis.json').write_text(json.dumps(data,indent=2))
print('## diagnosed',data['pid'],flush=True)
