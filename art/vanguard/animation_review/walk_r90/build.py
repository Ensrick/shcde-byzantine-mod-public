"""Apply approved R89 complete left-arm pose to preserved R87 walking motion."""
import bpy,json,sys,gc
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
pose=json.loads((HERE.parent/'walk_r89/manifest.json').read_text())
source=json.loads((HERE.parent/'walk_r87/manifest.json').read_text())
assert pose['author_review']=='accepted_static_pose_only'
assert h.sha(pose['scene'])==pose['sha256'] and h.sha(source['scene'])==source['sha256']
rig=bpy.data.objects[pose['rig']];h.c.ac.play(rig,bpy.data.actions[pose['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
names=('upperarm_l','lowerarm_l','hand_l')
carry={n:(list(rig.pose.bones[n].rotation_quaternion),list(rig.pose.bones[n].location),list(rig.pose.bones[n].scale)) for n in names}
approved={n:[list(row) for row in p.matrix] for n,p in rig.pose.bones.items()}
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=source['scene'])
rig=bpy.data.objects[source['rig']];ps=rig.pose.bones;scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[source['action']]);bases=[]
for i in range(129):
 f=1+i*.625;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 bases.append({n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()})
rig.animation_data_clear();keys={};last={}
for i,base in enumerate(bases):
 f=1+i*.625
 for n,p in ps.items():p.rotation_quaternion,p.location,p.scale=carry[n] if n in carry else base[n]
 bpy.context.view_layer.update()
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((f,float(v)))
action=h.c.ac.write_keys('Vanguard_R90_Approved_Elbow_Down_Walk',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=81;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
error=max(abs(x-y) for n,p in ps.items() for ra,rb in zip(p.matrix,approved[n]) for x,y in zip(ra,rb))
assert error<3e-5,('Approved checkpoint pose changed',error)
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r90');out.mkdir(parents=True,exist_ok=True)
dest=out/'vanguard_walk_r90.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={k:v for k,v in source.items() if k not in ('construction_rows','preview_gifs')}
m.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=source['scene'],source_sha256=source['sha256'],approved_carry={'scene':pose['scene'],'sha256':pose['sha256'],'action':pose['action'],'author_review':pose['author_review']},raw_render_root=str(out),status='Complete walking candidate from approved R89 carry; full equipped checks and visual review pending',author_review='pending_complete_walk',scope='Preserve all R87 gait and sword-arm motion. Apply only the approved R89 upperarm_l, lowerarm_l, hand_l local pose throughout the existing loop; no finger, geometry, equipment-mount or material edits.',approved_checkpoint_max_matrix_error=error,running_direction='Sprint, not jog. UAL1 Sprint_Loop discovered; separate future action and visual review.',preview_gifs=[])
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R90 full walk saved; approved pose error',error,flush=True)
