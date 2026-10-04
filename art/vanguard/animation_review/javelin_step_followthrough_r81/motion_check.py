"""Fresh saved R81 preservation, planted support and actual arm observations."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['sha256']
source=json.loads((HERE.parent/'javelin_lean_throw_r80/manifest.json').read_text());assert sha(source['scene'])==m['source_sha256']
changed=set(m['changed_curve_paths'])
def curves(a):return {(c.data_path,c.array_index):[(tuple(p.co),p.interpolation) for p in c.keyframe_points] for c in h.c.ac.channelbag(a).fcurves if c.data_path not in changed}
bpy.ops.wm.open_mainfile(filepath=source['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[source['action']]);base={};protected=curves(bpy.data.actions[source['action']])
for f in range(1,98):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 base[f]={n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in rig.pose.bones.items()}
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);assert curves(bpy.data.actions[m['action']])==protected
socket=Matrix(m['overhand_socket_hand_local']);rows=[];feet=None;prev=None
for f in range(1,98):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();ps=rig.pose.bones
 if f<=38 or f==97:
  for n,(q,l,s) in base[f].items():
   now=ps[n].rotation_quaternion;err=min(max(abs(a-b) for a,b in zip(q,now)),max(abs(a+b) for a,b in zip(q,now)))
   assert err<2e-6 and (l-ps[n].location).length<1e-6 and (s-ps[n].scale).length<1e-6,(f,n,'protected windup/end changed')
 foot={s:rig.matrix_world@ps['foot_'+s].head for s in 'lr'}
 if feet is None:feet={s:v.copy() for s,v in foot.items()}
 if 38<f<97:assert (foot['l']-feet['l']).length<1e-5,(f,'front foot drift',list(foot['l']-feet['l']))
 grip=rig.matrix_world@ps['hand_r'].matrix@socket
 if f<58:assert (grip.translation-bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world.translation).length<.0001
 metrics=h.metrics(type('Context',(),{'rig':rig})())
 up=(ps['spine_03'].matrix.to_3x3().normalized().inverted()@ps['upperarm_r'].matrix.to_3x3().normalized())
 delta=0;axial=0
 if prev is not None:
  delta=math.degrees(prev.to_quaternion().rotation_difference(up.to_quaternion()).angle);delta=min(delta,360-delta)
  z=prev.col[1].rotation_difference(up.col[1])@prev.col[2]
  axial=math.degrees(math.atan2(z.cross(up.col[2]).dot(up.col[1]),z.dot(up.col[2])))
 rows.append({'frame':f,'right_foot':list(foot['r']),'left_foot':list(foot['l']),'wrist_deg':metrics['wrist_deg'],'hinge_error_deg':metrics['hinge_error_deg'],'elbow_flex_deg':metrics['elbow_flex_deg'],'body_relative_upperarm_step_deg':delta,'incremental_shoulder_axial_turn_deg':axial,'grip':list(grip.translation)})
 prev=up.copy()
assert max(r['hinge_error_deg'] for r in rows[58:96])<.2
assert max(r['wrist_deg'] for r in rows)<25
assert max(r['body_relative_upperarm_step_deg'] for r in rows[58:])<16,sorted(rows[58:],key=lambda r:r['body_relative_upperarm_step_deg'],reverse=True)[:3]
assert max(abs(r['incremental_shoulder_axial_turn_deg']) for r in rows[58:75])<1
step=rows[37]['right_foot'][1]-rows[55]['right_foot'][1];assert step>.35,('no forward throwing step',step)
assert abs(rows[55]['right_foot'][2]-rows[0]['right_foot'][2])<1e-5
report={'sha256':m['sha256'],'source_sha256':m['source_sha256'],'protected_animation_channels_exact':len(protected),'windup_exact_frames':[1,38],'source_end_pose_exact':97,'right_forward_step_m':step,'landing_frame':56,'release_frame':58,'rows':rows,'scope':'Saved windup/end and protected curves, planted front ankle, landing, held grip, elbow calibration and body-relative shoulder continuity; not clinical or continuous collision certification.'}
(HERE/'motion_checks.json').write_text(json.dumps(report,indent=2)+'\n');print('## R81 saved arm and forward step checked',step,flush=True)
