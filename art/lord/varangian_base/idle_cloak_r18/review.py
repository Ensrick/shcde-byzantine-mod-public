"""Source/candidate complete idle contact audit and multi-angle production previews."""
import bpy,sys,json,hashlib,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,render_sprites as rs,game_team_tint,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath)
data_dir=candidate.parent;sample_path=data_dir/'review_samples.npz' if (data_dir/'review_samples.npz').exists() else data_dir/'native_samples.npz';data=np.load(sample_path);raw=data['review_positions'];assert len(raw)==181
source=Path('C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2/Lord_Neck_Guard_R17.blend')
def action_hashes():
 return {a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
candidate_actions=action_hashes();scene=bpy.context.scene;cape=bpy.data.objects['Lord_R18_Idle_Native_Cloth_Replay'];solid=cape.modifiers['R18 two millimetre cloth']
reference_names=[o.name for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=cape];checks=[];replay=0.;preserve={}
contacts=['Male_Peasant_Arms','Male_Peasant_Body','CC0_Head_Only','Varangian_Armour_Torso','Lord_R14_Lamellar_Torso','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_Helmet_Cylinder.001']
for i in range(181):
 scene.frame_set(660+i);bpy.context.view_layer.update();solid.show_viewport=False;v,t=gk.world_mesh(cape);solid.show_viewport=True
 replay=max(replay,float(np.linalg.norm(v-raw[i],axis=1).max()));shell,st=gk.world_mesh(cape);tree=BVHTree.FromPolygons(shell,st,all_triangles=True)
 row={'frame':660+i,'contacts':{}}
 for n in contacts:
  q,f=gk.world_mesh(bpy.data.objects[n]);pairs=len(tree.overlap(BVHTree.FromPolygons(q,f,all_triangles=True)))
  if pairs:row['contacts'][n]=pairs
 if i%15==0:
  row['nonadjacent_base_self_pairs']=len([(a,b) for a,b in BVHTree.FromPolygons(v,t,all_triangles=True).overlap(BVHTree.FromPolygons(v,t,all_triangles=True)) if a<b and not set(t[a])&set(t[b])])
 if i in [0,30,60,90,120,150,180]:
  preserve[i]={}
  for n in reference_names:
   q,f=gk.world_mesh(bpy.data.objects[n]);preserve[i][n]=hashlib.sha256(q.tobytes()+f.tobytes()).hexdigest()
 checks.append(row)
 assert time.monotonic()>0
 if i%30==0:print('## R18 saved audit frame',660+i,flush=True)
assert replay<.00001,('Saved cloth replay mismatch',replay)
step=np.linalg.norm(np.diff(raw,axis=0),axis=2);loop=float(np.linalg.norm(raw[0]-raw[-1],axis=1).max());movement=float(np.linalg.norm(raw-raw[0],axis=2).max())
assert movement>.0005,('Frozen review regression',movement)
bpy.ops.wm.open_mainfile(filepath=str(source));source_actions=action_hashes();assert all(candidate_actions.get(n)==h for n,h in source_actions.items()),'Source action changed'
for i,values in preserve.items():
 bpy.context.scene.frame_set(660+i);bpy.context.view_layer.update()
 for n,expected in values.items():
  q,f=gk.world_mesh(bpy.data.objects[n]);assert hashlib.sha256(q.tobytes()+f.tobytes()).hexdigest()==expected,('Body/equipment changed',n,i)
report=dict(status='WIP - visual review required',candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),source_sha256=cp.sha_file(source),reference_frames=[660,840],replay_error_m=replay,maximum_review_movement_m=movement,maximum_display_step_m=float(step.max()),loop_position_gap_m=loop,declared_position_loop_closure=json.loads((data_dir/'closure.json').read_text()) if (data_dir/'closure.json').exists() else None,body_equipment_preserved_at_frames=[660+i for i in preserve],original_actions_preserved=len(source_actions),contact_samples=checks,limitations=['Whole-frame contact observations, not continuous-time certification.','Untouched native archive retained; declared display closure is separate where applicable.','Full-body source actions preserved, no new Lord posing. No sprite export or install.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R18 audit metrics',json.dumps({k:v for k,v in report.items() if k!='contact_samples'}),flush=True)
bpy.ops.wm.open_mainfile(filepath=str(candidate));scene=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front_left',Vector((3,-4,.16))),('rear_left',Vector((3,4,.16)))]:
 folder=out/key;folder.mkdir();cam=gk.ensure_camera('Lord_R18_'+key);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
 for i,f in enumerate(range(660,841,2)):
  scene.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,folder/f'frame_{i:03d}.png',(520,560))
  if i%15==0:print('## R18 review render',key,i,'/90',flush=True)
 (folder/'receipt.json').write_text(json.dumps(dict(source_frames=list(range(660,841,2)),fps=30,samples=4,dimensions=[520,560],candidate_sha256=cp.sha_file(candidate),scope='Complete three-second idle, every second actual60Hz sample. Production lights/materials/tint, OIDN. No interpolated video frames.'),indent=2))
print('## R18 review renders complete',str(out),flush=True)
