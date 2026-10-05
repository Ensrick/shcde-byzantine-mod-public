"""Whole-body Sprint_Loop with equipped arm offsets and original rigid grips."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'walk_r90/manifest.json').read_text());d=json.loads((HERE/'donor_capture.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']==d['carry_sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']]);scene.frame_set(1);bpy.context.view_layer.update()
seedlo=ps['lowerarm_l'].matrix.to_3x3().normalized();seedhand=ps['hand_l'].matrix.to_3x3().normalized();seedfore=ps['hand_l'].head-ps['lowerarm_l'].head
rig.animation_data_clear()
weights={'clavicle_r':.25,'upperarm_r':.40,'lowerarm_r':.25,'clavicle_l':.12}
means={}
for n in weights:
 qs=[Quaternion(r['pose'][n]['q']) for r in d['rows'][:-1]];acc=Vector((0,0,0,0))
 for q in qs:q.make_compatible(qs[0]);acc+=Vector(q)
 means[n]=Quaternion(tuple(acc));means[n].normalize()
finger_names=set(m['fingers']);arm=set(weights)|{'upperarm_l','lowerarm_l','hand_l','hand_r'}
def frame(y,z):
 y=y.normalized();z=(z-y*z.dot(y)).normalized();return Matrix((y,z,y.cross(z))).transposed()
def clear_stride():
 S,E,W=[ps[n].head.copy() for n in ('upperarm_l','lowerarm_l','hand_l')]
 body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()
 a=(E-S).length; yaw=body.to_euler().z;flat=Matrix.Rotation(yaw,3,'Z');carryturn=Matrix.Rotation(yaw+math.radians(45),3,'Z')
 elbow=S+flat@(Vector((.45,-.25,-.86)).normalized()*a);target=elbow+carryturn@seedfore
 up=(elbow-S).normalized();fore=(target-elbow).normalized();hinge=up.cross(fore).normalized()
 bu=rig.data.bones['upperarm_l'].matrix_local.to_3x3().normalized();bl=rig.data.bones['lowerarm_l'].matrix_local.to_3x3().normalized();bh=bu.col[1].cross(bl.col[1]).normalized()
 ru=frame(up,hinge)@frame(bu.col[1],bh).transposed()@bu;rl=frame(fore,hinge)@frame(bl.col[1],bh).transposed()@bl
 rl=carryturn@seedlo
 for n,rot,pos in [('upperarm_l',ru,S),('lowerarm_l',rl,elbow),('hand_l',carryturn@seedhand,target)]:ps[n].matrix=Matrix.Translation(pos)@rot.to_4x4();bpy.context.view_layer.update()
 assert (ps['hand_l'].head-target).length<3e-5
 hand=ps['hand_l'];wrist=hand.head.copy();knuckle=(ps['middle_01_l'].head-wrist).normalized();hand.matrix=Matrix.Translation(wrist)@(knuckle.rotation_difference(fore).to_matrix()@hand.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
def pose(row):
 for n,p in ps.items():
  src=row['pose'][n];base=d['carry'][n]
  if n in finger_names or n in arm:
   p.rotation_quaternion=Quaternion(base['q']);p.location=base['loc'];p.scale=base['scale']
   if n in weights:
    delta=Quaternion(src['q'])@means[n].inverted();delta.normalize();p.rotation_quaternion=Quaternion().slerp(delta,weights[n])@Quaternion(base['q'])
  else:p.rotation_quaternion=src['q'];p.location=src['loc'];p.scale=base['scale']
 bpy.context.view_layer.update()
 # Move the full carrying chain a few degrees outward; do not slide a hand or weapon.
 shoulder=ps['upperarm_r'].head.copy();body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()
 outward=Matrix.Rotation(math.radians(10),3,body@Vector((0,1,0)))
 ps['upperarm_r'].matrix=Matrix.Translation(shoulder)@(outward@ps['upperarm_r'].matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
 # Sprint carries the drawn blade with a bent elbow, clear of the ground.
 elbow=ps['lowerarm_r'].head.copy();upper=(elbow-ps['upperarm_r'].head).normalized();fore=(ps['hand_r'].head-elbow).normalized();hinge=upper.cross(fore).normalized()
 flex=Matrix.Rotation(math.radians(35),3,hinge)
 ps['lowerarm_r'].matrix=Matrix.Translation(elbow)@(flex@ps['lowerarm_r'].matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update();clear_stride()
# One constant floor correction preserves the sprint's original support/flight motion.
mins=[]
for row in d['rows']:
 pose(row);verts,_=h.c.ac.world_mesh(bpy.data.objects['Male_Peasant_Feet']);mins.append(float(verts[:,2].min()))
floor_shift=-min(mins);world_dir=(rig.matrix_world.to_3x3()@Vector((0,0,1))).z;shift=floor_shift/world_dir
keys={};last={};rows=[]
for row in d['rows']:
 pose(row);ps['root'].location.z+=shift;bpy.context.view_layer.update()
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((row['frame'],float(v)))
 rows.append(dict(frame=row['frame'],left_wrist=list(ps['hand_l'].head),right_wrist=list(ps['hand_r'].head),shield_elbow_below_shoulder=ps['upperarm_l'].head.z-ps['lowerarm_l'].head.z,shield_elbow_bend_deg=math.degrees((ps['lowerarm_l'].head-ps['upperarm_l'].head).angle(ps['hand_l'].head-ps['lowerarm_l'].head))))
action=h.c.ac.write_keys('Vanguard_R91_Equipped_Sprint_Loop',rig,keys);h.c.ac.play(rig,action);scene.frame_start=1;scene.frame_end=41;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-r91/clearance_r3');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_sprint_r91.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new={k:m[k] for k in ('rig','geometry','fingers','shield_mount','sword_mount')};new.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=m['scene'],source_sha256=m['sha256'],raw_render_root=str(out),status='Equipped Sprint_Loop candidate; full checks and visual review pending',author_review='pending_complete_sprint',frames=[1,41],fps=60,duration_seconds=2/3,source_clip={k:d[k] for k in ('source','sha256','action','source_frames','source_fps','rig_audit')},arm_swing_weights=weights,constant_ground_shift_world=floor_shift,shield_carry=dict(upperarm_direction_yaw_frame=[.45,-.25,-.86],standing_forearm_yaw_degrees=45,description='Whole lowered upper arm and bent elbow; rigid original forearm/shield relationship yawed outward to clear running knees/boots. Original grip and straight wrist retained.'),body_motion='All non-equipped-body and leg rotations from full rest-aware UAL1 Sprint_Loop; no gait slowing or root-per-frame grounding.',construction_rows=rows,installed_in_game=False)
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n');print('## Equipped sprint saved, constant floor shift',floor_shift,'raw sole range',min(mins),max(mins),flush=True)
