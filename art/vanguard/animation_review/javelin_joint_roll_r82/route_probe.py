"""Find an arm direction arc without hiding a large return-axis twist."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);ps=rig.pose.bones;poses={}
for f in (1,58,75):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();chest=ps['spine_03'].matrix.to_3x3().normalized();up=chest.inverted()@ps['upperarm_r'].matrix.to_3x3().normalized();poses[f]=up.copy()
 if f==58:reference_chest=chest.copy()
a=poses[58];c=poses[1];down=poses[75].col[1]
def transport(mat,target):return mat.col[1].rotation_difference(target).to_matrix()@mat
def residual(mat,target):
 z=mat.col[1].rotation_difference(target.col[1])@mat.col[2]
 return math.degrees(math.atan2(z.cross(target.col[2]).dot(target.col[1]),z.dot(target.col[2])))
rows=[]
for x in (-.75,-.5,-.25,0):
 for y in (-1,-.75,-.5,-.25,0,.25):
  for z in (-.5,-.25,0,.25,.5):
   world=Vector((x,y,z))
   if world.length<.01:continue
   world.normalize();via=reference_chest.inverted()@world
   b=transport(a,via);low=transport(b,down);end=transport(low,c.col[1]);roll=residual(end,c)
   arc=sum(math.degrees(u.angle(v)) for u,v in [(a.col[1],via),(via,down),(down,c.col[1])])
   rows.append({'via_world':list(world),'via_local':list(via),'remaining_return_roll_deg':roll,'total_direction_arc_deg':arc,'cost':abs(roll)*2+arc*.12})
rows.sort(key=lambda r:r['cost']);(HERE/'route_probe.json').write_text(json.dumps(rows[:20],indent=2)+'\n');print('## best routes',rows[:5],flush=True)
