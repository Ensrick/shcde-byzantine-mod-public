"""Observe cumulative anatomical chain roll, not just per-frame angle limits."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json' if (HERE/'manifest.json').exists() else HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());rig=bpy.data.objects[m['rig']];rest=h.b2.arm_rest(rig,'r')
def angle(a,b):
 r=a.col[1].rotation_difference(b.col[1]);z=r@a.col[2]
 return math.degrees(math.atan2(z.cross(b.col[2]).dot(b.col[1]),z.dot(b.col[2])))
def measure(action,frames):
 h.c.ac.play(rig,bpy.data.actions[action]);rows=[];prev=None
 for f in frames:
  bpy.context.scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones
  up=p['upperarm_r'].matrix.to_3x3().normalized();lo=p['lowerarm_r'].matrix.to_3x3().normalized();hand=p['hand_r'].matrix.to_3x3().normalized()
  chest=p['spine_03'].matrix.to_3x3().normalized();upper=chest.inverted()@up
  hinge=up@rest['up_local'].col[1];lo0=h.b2._basis(lo.col[1],hinge)@rest['lo_local'].transposed();lr=lo0.inverted()@lo
  roll=math.degrees(math.atan2(lr[0][2],lr[0][0]));hr=lo.inverted()@hand
  rows.append({'frame':f,'forearm_roll_deg':roll,'shoulder_roll_step_deg':angle(prev,upper) if prev is not None else 0,'wrist_local_quaternion':list(hr.to_quaternion()),'shoulder_quaternion':list(upper.to_quaternion()),'shoulder_axis':list(upper.col[1]),'elbow_hinge':list(hinge),'wrist_head':list(p['hand_r'].head)})
  prev=upper.copy()
 return rows
rows=measure(m['action'],range(1,98));donor=measure('R75_Original_OverhandThrow_Retarget',range(8,19))
out={'scene_sha256':m['sha256'],'candidate':rows,'original_retarg_reference':donor,'scope':'Joint chain angular observations; numeric limits are not artistic certification.'}
(HERE/('candidate_joint_diagnosis.json' if (HERE/'manifest.json').exists() else 'joint_diagnosis.json')).write_text(json.dumps(out,indent=2)+'\n')
for lo,hi in [(1,18),(18,38),(38,58),(58,75),(75,97)]:
 r=[x for x in rows if lo<=x['frame']<=hi]
 print('## phase',lo,hi,'forearm roll',r[0]['forearm_roll_deg'],r[-1]['forearm_roll_deg'],'shoulder net roll',sum(x['shoulder_roll_step_deg'] for x in r[1:]),flush=True)
