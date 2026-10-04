"""Actual saved elbow displacement and unchanged loaded shaft target."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'))
import common as h
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(bpy.data.filepath)==m['sha256']
source=json.loads((HERE.parent/'javelin_elbow_out_r78/manifest.json').read_text());assert sha(m['source_scene'])==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=m['source_scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[source['action']]);base={}
changed_paths={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_r','lowerarm_r','hand_r')}
def protected_channels(action):
 return {(curve.data_path,curve.array_index):[(tuple(p.co),p.interpolation) for p in curve.keyframe_points] for curve in h.c.ac.channelbag(action).fcurves if curve.data_path not in changed_paths}
protected=protected_channels(bpy.data.actions[source['action']])
for f in range(1,98):
 scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones
 out=(rig.matrix_world.to_3x3()@(-h.b2.torso_frame(type('Ctx',(),{'rig':rig})())['lat'])).normalized()
 tip=(rig.matrix_world.to_3x3()@((p['lowerarm_r'].head-p['upperarm_r'].head).normalized()-(p['hand_r'].head-p['lowerarm_r'].head).normalized())).normalized()
 base[f]={'elbow':(rig.matrix_world@p['lowerarm_r'].head).copy(),'out':out,'elbow_tip_outward_dot':tip.dot(out),'upper':p['upperarm_r'].matrix.to_3x3().normalized().copy(),'grip':bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world.copy(),'all_pose':{n:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for n,b in p.items()},'non_arm':{n:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for n,b in p.items() if n not in ('upperarm_r','lowerarm_r','hand_r')}}
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
assert protected_channels(bpy.data.actions[m['action']])==protected,'Protected animation channels differ'
for f in range(1,98):
 scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones;ref=base[f]
 for n,(q,l,s) in ref['non_arm'].items():
  # Compare quaternion components up to sign: acos-based angle can report
  # a spurious tiny rotation even for identical float32 orientations.
  current=p[n].rotation_quaternion
  qerror=min(max(abs(a-b) for a,b in zip(q,current)),max(abs(a+b) for a,b in zip(q,current)))
  assert qerror<2e-6 and (l-p[n].location).length<1e-6 and (s-p[n].scale).length<1e-6,(f,n,qerror)
 if f==1 or f>=40:
  for n,(q,l,scale) in ref['all_pose'].items():
   current=p[n].rotation_quaternion
   qerror=min(max(abs(a-b) for a,b in zip(q,current)),max(abs(a+b) for a,b in zip(q,current)))
   assert qerror<2e-6 and (l-p[n].location).length<1e-6 and (scale-p[n].scale).length<1e-6,(f,n,'protected later action changed')
 if not 18<=f<=57:continue
 elbow=rig.matrix_world@p['lowerarm_r'].head;gain=(elbow-ref['elbow']).dot(ref['out']);upper=p['upperarm_r'].matrix.to_3x3().normalized();y,z=upper.col[1],upper.col[2];y0,z0=ref['upper'].col[1],ref['upper'].col[2];transport=y0.rotation_difference(y)@z0;axial=math.degrees(math.atan2(transport.cross(z).dot(y),transport.dot(z)));weapon=bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world;position=(weapon.translation-ref['grip'].translation).length;axis=math.degrees(weapon.to_3x3().col[2].normalized().angle(ref['grip'].to_3x3().col[2].normalized()))
 target=.020*(1-(lambda t:t*t*(3-2*t))(min(1,max(0,(f-18)/22))))
 assert abs(gain-target)<.0031 and abs(axial)<=12.01 and position<.0001 and axis<.05,(f,gain,target,axial,position,axis)
 if f>=40:assert (elbow-ref['elbow']).length<.00001,(f,'later elbow changed')
 tip=(rig.matrix_world.to_3x3()@((p['lowerarm_r'].head-p['upperarm_r'].head).normalized()-(p['hand_r'].head-p['lowerarm_r'].head).normalized())).normalized();tip_dot=tip.dot(ref['out'])
 # Outward centre movement is the current requested correction; report bend direction separately.
 rows.append({'frame':f,'target_outward_gain_m':target,'actual_elbow_outward_gain_m':gain,'elbow_bend_outward_dot_before':ref['elbow_tip_outward_dot'],'elbow_bend_outward_dot_after':tip_dot,'actual_extra_shoulder_roll_deg':axial,'actual_loaded_grip_position_error_m':position,'actual_loaded_shaft_axis_error_deg':axis})
(HERE/'elbow_verification.json').write_text(json.dumps({'scene_sha256':m['sha256'],'reference_sha256':m['source_sha256'],'loaded_samples':40,'non_right_arm_pose_samples':97,'entire_pose_preserved_samples':[1]+list(range(40,98)),'protected_animation_channels_exact':len(protected),'rows':rows,'scope':'Actual relative elbow movement, shoulder turn, loaded weapon target, exact protected curves and non-right-arm pose preservation; not anatomical or artistic certification'},indent=2))
print('## R79 actual opening elbow outward range',min(r['actual_elbow_outward_gain_m'] for r in rows),max(r['actual_elbow_outward_gain_m'] for r in rows),flush=True)
