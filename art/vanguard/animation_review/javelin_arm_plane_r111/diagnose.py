"""Inspect the actual elbow plane and palm path of rejected R110."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_throw_revision_r110/manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];ctx=SimpleNamespace(rig=rig);p=rig.pose.bones
h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
for f in (1,18,30,38,49,54,57,58,60,62,65,70,76,90,101):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();t=h.b2.torso_frame(ctx)
 basis=[-t['lat'],-t['dep'],t['axis']];S=p['upperarm_r'].head;E=p['lowerarm_r'].head;W=p['hand_r'].head
 u=(E-S).normalized();lo=(W-E).normalized();plane=u.cross(lo).normalized();palm=bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world
 row={'frame':f,'elbow_out_forward_up':[round((E-S).dot(a),5) for a in basis],'wrist_out_forward_up':[round((W-S).dot(a),5) for a in basis],'hinge_normal_out_forward_up':[round(plane.dot(a),5) for a in basis], 'bend':round(math.degrees(u.angle(lo)),2),'palm_world':list(palm.translation),'metrics':h.metrics(ctx)}
 rows.append(row);print('## ARM',json.dumps({k:v for k,v in row.items() if k!='metrics'}),flush=True)
(HERE/'baseline_arm_planes.json').write_text(json.dumps({'scene_sha256':m['sha256'],'rows':rows,'axes':'torso right, forward, up; geometric bending plane normal, not clinical calibration'},indent=2)+'\n')
