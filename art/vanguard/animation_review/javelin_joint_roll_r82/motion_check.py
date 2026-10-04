"""Saved whole action: preserved step/grip, loop and cumulative arm roll."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['sha256']
source=json.loads((HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());assert sha(source['scene'])==m['source_sha256']
changed=set(m['changed_curve_paths'])
def curves(a):return {(c.data_path,c.array_index):[(tuple(p.co),p.interpolation) for p in c.keyframe_points] for c in h.c.ac.channelbag(a).fcurves if c.data_path not in changed}
bpy.ops.wm.open_mainfile(filepath=source['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[source['action']]);oldcurves=curves(bpy.data.actions[source['action']]);old={}
for f in range(1,98):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();old[f]={n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in rig.pose.bones.items()}
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);assert curves(bpy.data.actions[m['action']])==oldcurves
rest=h.b2.arm_rest(rig,'r');socket=Matrix(m['overhand_socket_hand_local']);rows=[];prev=None;first=None
for f in range(1,98):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();ps=rig.pose.bones
 for n,(q,l,s) in old[f].items():
  now=ps[n].rotation_quaternion;err=min(max(abs(a-b) for a,b in zip(q,now)),max(abs(a+b) for a,b in zip(q,now)))
  if n not in ('upperarm_r','lowerarm_r','hand_r') or 18<=f<=58:assert err<2e-6,(f,n,'unrequested pose change')
  assert (l-ps[n].location).length<1e-6 and (s-ps[n].scale).length<1e-6,(f,n,'location/scale changed')
 up=ps['upperarm_r'].matrix.to_3x3().normalized();lo=ps['lowerarm_r'].matrix.to_3x3().normalized();ch=ps['spine_03'].matrix.to_3x3().normalized();u=ch.inverted()@up
 hinge=up@rest['up_local'].col[1];lo0=h.b2._basis(lo.col[1],hinge)@rest['lo_local'].transposed();lr=lo0.inverted()@lo;roll=math.degrees(math.atan2(lr[0][2],lr[0][0]))
 axial=0;step=0
 if prev is not None:
  z=prev.col[1].rotation_difference(u.col[1])@prev.col[2];axial=math.degrees(math.atan2(z.cross(u.col[2]).dot(u.col[1]),z.dot(u.col[2])))
  step=math.degrees(prev.to_quaternion().rotation_difference(u.to_quaternion()).angle);step=min(step,360-step)
 metrics=h.metrics(type('Context',(),{'rig':rig})());grip=rig.matrix_world@ps['hand_r'].matrix@socket
 if f<58:assert (grip.translation-bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world.translation).length<.0001
 if first is None:first={n:p.matrix.to_quaternion() for n,p in ps.items()}
 rows.append({'frame':f,'forearm_roll_deg':roll,'shoulder_roll_step_deg':axial,'upperarm_step_deg':step,'wrist_deg':metrics['wrist_deg'],'hinge_error_deg':metrics['hinge_error_deg']});prev=u.copy()
loop={n:min(math.degrees(first[n].rotation_difference(p.matrix.to_quaternion()).angle),360-math.degrees(first[n].rotation_difference(p.matrix.to_quaternion()).angle)) for n,p in ps.items()};assert max(loop.values())<.1
assert max(r['wrist_deg'] for r in rows)<25
assert max(r['hinge_error_deg'] for r in rows)<.2
assert max(r['upperarm_step_deg'] for r in rows)<16
phases=[]
for a,b in [(1,18),(18,38),(38,58),(58,75),(75,97)]:
 r=rows[a-1:b];total=sum(abs(x['shoulder_roll_step_deg']) for x in r[1:]);turn=abs(r[-1]['forearm_roll_deg']-r[0]['forearm_roll_deg'])
 assert total<20,(a,b,'cumulative shoulder roll',total)
 assert turn<25,(a,b,'forearm roll phase',turn)
 phases.append({'frames':[a,b],'absolute_cumulative_shoulder_roll_deg':total,'forearm_endpoint_roll_change_deg':turn})
r={'sha256':m['sha256'],'protected_animation_channels_exact':len(oldcurves),'loaded_arm_exact_frames':[18,58],'all_body_step_shield_fingers_preserved':True,'loop_joint_error_deg':loop,'phases':phases,'rows':rows,'scope':'Actual saved phase rotation, loop and protected pose/curves/hand socket; local review thresholds, not universal anatomical certification.'}
(HERE/'motion_checks.json').write_text(json.dumps(r,indent=2)+'\n');print('## R82 cumulative roll checks',phases,flush=True)
