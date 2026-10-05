"""Scoped correction of the saved R91 sprint: torso lift and steadier shield."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'sprint_r91/manifest.json').read_text())
assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']])
samples=[]
for i in range(129):
 f=1+i*.3125;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()
 samples.append(dict(frame=f,yaw=body.to_euler().z,pose={n:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale),matrix=[list(row) for row in p.matrix]) for n,p in ps.items()}))
mean_yaw=sum(r['yaw'] for r in samples[:-1])/128
scene.frame_set(1);bpy.context.view_layer.update()
seed_yaw=samples[0]['yaw'];seedfore=ps['hand_l'].head-ps['lowerarm_l'].head
seedlo=ps['lowerarm_l'].matrix.to_3x3().normalized();seedhand=ps['hand_l'].matrix.to_3x3().normalized()
rig.animation_data_clear()
COUNTERPITCH=-16;YAW_GAIN=.2
def frame(y,z):
 y=y.normalized();z=(z-y*z.dot(y)).normalized();return Matrix((y,z,y.cross(z))).transposed()
def lean():
 v=ps['neck_01'].head-ps['spine_01'].head
 return math.degrees(math.atan2(-v.y,v.z))
keys={};last={};rows=[]
for row in samples:
 for n,p in ps.items():
  r=row['pose'][n];p.rotation_quaternion=r['q'];p.location=r['loc'];p.scale=r['scale']
 bpy.context.view_layer.update();before=lean()
 # Lift the whole upper-body chain at the waist. Local sword-chain motion stays exact.
 p=ps['spine_01'];pos=p.head.copy();rot=Matrix.Rotation(math.radians(COUNTERPITCH),3,'X')
 p.matrix=Matrix.Translation(pos)@(rot@p.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
 # The shield has a root-facing carry, with only 20% of chest-yaw variation.
 yaw=mean_yaw+YAW_GAIN*(row['yaw']-mean_yaw)
 delta=Matrix.Rotation(yaw-seed_yaw,3,'Z');flat=Matrix.Rotation(yaw,3,'Z')
 S=ps['upperarm_l'].head.copy();a=(ps['lowerarm_l'].head-S).length
 E=S+flat@(Vector((.45,-.25,-.86)).normalized()*a);W=E+delta@seedfore
 up=(E-S).normalized();fore=(W-E).normalized();hinge=up.cross(fore).normalized()
 bu=rig.data.bones['upperarm_l'].matrix_local.to_3x3().normalized();bl=rig.data.bones['lowerarm_l'].matrix_local.to_3x3().normalized();bh=bu.col[1].cross(bl.col[1]).normalized()
 ru=frame(up,hinge)@frame(bu.col[1],bh).transposed()@bu
 for n,R,P in [('upperarm_l',ru,S),('lowerarm_l',delta@seedlo,E),('hand_l',delta@seedhand,W)]:
  ps[n].matrix=Matrix.Translation(P)@R.to_4x4();bpy.context.view_layer.update()
 assert (ps['hand_l'].head-W).length<3e-5
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((row['frame'],float(v)))
 rows.append(dict(frame=row['frame'],trunk_forward_pitch_before=before,trunk_forward_pitch_after=lean(),chest_yaw_before=math.degrees(row['yaw']),shield_carry_yaw_after=math.degrees(yaw)))
action=h.c.ac.write_keys('Vanguard_R92_Upright_Guarded_Sprint',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=41;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-guard-r92');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_sprint_guard_r92.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new={k:m[k] for k in ('rig','geometry','fingers','shield_mount','sword_mount','source_clip','constant_ground_shift_world')}
new.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=m['scene'],source_sha256=m['sha256'],raw_render_root=str(out),frames=[1,41],fps=60,duration_seconds=2/3,status='Torso-lift and steadier guarded shield candidate; complete checks and review pending',author_review='pending_complete_sprint',installed_in_game=False,counterpitch_degrees=COUNTERPITCH,shield_yaw_gain=YAW_GAIN,construction_rows=rows,allowed_changed_local_bones=['spine_01','upperarm_l','lowerarm_l','hand_l'],protected_details='R91 sword-arm local motion, full pelvis/leg gait and timing, meshes/fingers/materials/sockets and native guarded rig; R90 accepted walk unchanged.')
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
(HERE/'source_capture.json').write_text('{"source_sha256": '+json.dumps(m['sha256'])+', "rows": [\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in samples)+'\n]}\n')
print('## R92 saved; trunk pitch before/after',min(r['trunk_forward_pitch_before'] for r in rows),max(r['trunk_forward_pitch_before'] for r in rows),min(r['trunk_forward_pitch_after'] for r in rows),max(r['trunk_forward_pitch_after'] for r in rows),flush=True)
