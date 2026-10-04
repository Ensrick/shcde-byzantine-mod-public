"""Independent saved-motion preservation, support, grip and travel observations."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'))
import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['sha256']
source=json.loads((HERE.parent/'javelin_start_wider_r79/manifest.json').read_text())
assert sha(source['scene'])==m['source_sha256']
changed={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_r','lowerarm_r','hand_r','spine_01','spine_02','spine_03','upperarm_l','lowerarm_l','hand_l')}
def protected(a):return {(c.data_path,c.array_index):[(tuple(p.co),p.interpolation) for p in c.keyframe_points] for c in h.c.ac.channelbag(a).fcurves if c.data_path not in changed}
def lean(rig):
 axis=(rig.matrix_world.to_3x3()@rig.pose.bones['spine_03'].matrix.col[1].xyz).normalized()
 return math.degrees(math.atan2(-axis.y,axis.z))
bpy.ops.wm.open_mainfile(filepath=source['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[source['action']]);curves=protected(bpy.data.actions[source['action']]);base={}
for f in range(1,98):
 scene.frame_set(f);bpy.context.view_layer.update()
 base[f]={'feet':{s:(rig.matrix_world@rig.pose.bones['foot_'+s].head).copy() for s in 'lr'},'lean':lean(rig),'pose':{n:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for n,b in rig.pose.bones.items()}}
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']]);assert protected(bpy.data.actions[m['action']])==curves
socket=Matrix(m['overhand_socket_hand_local']);rows=[]
for f in range(1,98):
 scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones
 if f in (1,97):
  for n,(q,l,s) in base[f]['pose'].items():
   now=p[n].rotation_quaternion;err=min(max(abs(a-b) for a,b in zip(q,now)),max(abs(a+b) for a,b in zip(q,now)))
   assert err<2e-6 and (l-p[n].location).length<1e-6 and (s-p[n].scale).length<1e-6,(f,n,'end pose changed')
 foot=max((rig.matrix_world@p['foot_'+s].head-base[f]['feet'][s]).length for s in 'lr');assert foot<1e-5,(f,'foot support changed',foot)
 palm=rig.matrix_world@p['hand_r'].matrix@socket;held=f<m['release_frame']
 weapon=bpy.data.objects['Vanguard_Javelin_Throw'];grip=(palm.translation-weapon.matrix_world.translation).length
 if held:assert grip<.0001,(f,grip)
 metrics=h.metrics(type('Context',(),{'rig':rig})())
 rows.append({'frame':f,'torso_lean_deg':lean(rig),'torso_lean_change_from_r79_deg':lean(rig)-base[f]['lean'],'foot_error_m':foot,'grip':list(palm.translation),'held_grip_error_m':grip if held else None,'wrist_deg':metrics['wrist_deg'],'hinge_error_deg':metrics['hinge_error_deg'],'elbow_flex_deg':metrics['elbow_flex_deg']})
wind=rows[37];release=rows[56];travel=wind['grip'][1]-release['grip'][1]
assert wind['torso_lean_change_from_r79_deg']<-5,wind
assert rows[57]['torso_lean_change_from_r79_deg']>8,rows[57]
assert travel>.20,('insufficient forward hand travel',travel)
report={'scene_sha256':m['sha256'],'source_sha256':m['source_sha256'],'protected_animation_channels_exact':len(curves),'foot_support_samples':97,'source_end_poses_exact':[1,97],'windup_to_last_held_forward_hand_travel_m':travel,'rows':rows,'scope':'Actual saved support/end poses/curve preservation, grip, measured chest lean and forward travel. Hinge/wrist observations are local calibration, not clinical or artistic certification.'}
(HERE/'motion_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('## R80 measured forward hand travel',travel,'protected channels',len(curves),flush=True)
