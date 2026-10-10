"""Reopened whole-walk replay/contact/preservation check and complete two views."""
import bpy,sys,json,hashlib,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,render_sprites as rs,game_team_tint,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath);d=np.load(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/native_v3/native_samples.npz'));raw=d['review_positions'];assert len(raw)==121
source=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/prepared_v3/Lord_Armed_Walk_R19_PREPARED.blend');s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];solid=cape.modifiers['R19 two millimetre cloth']
def hashes():return {a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
saved_actions=hashes();protected=[o.name for o in s.objects if o.type=='MESH' and not o.hide_render and o!=cape];reference={};bone_ref={};replay=0.;contacts=[]
names=['Male_Peasant_Arms','Male_Peasant_Body','Male_Peasant_Legs','CC0_Head_Only','Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Armour_Throat','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_R12_Articulated_Lamellar_Skirt','Lord_Helmet_Cylinder.001']
for i in range(121):
 s.frame_set(240+i);bpy.context.view_layer.update();solid.show_viewport=False;v,t=gk.world_mesh(cape);solid.show_viewport=True;replay=max(replay,float(np.linalg.norm(v-raw[i],axis=1).max()));shell,st=gk.world_mesh(cape);tree=BVHTree.FromPolygons(shell,st,all_triangles=True);row=dict(frame=240+i,contacts={})
 for n in names:
  q,f=gk.world_mesh(bpy.data.objects[n]);pairs=len(tree.overlap(BVHTree.FromPolygons(q,f,all_triangles=True)))
  if pairs:row['contacts'][n]=pairs
 if i%10==0:
  bt=BVHTree.FromPolygons(v,t,all_triangles=True);row['nonadjacent_self_pairs']=len([(a,b) for a,b in bt.overlap(bt) if a<b and not set(t[a])&set(t[b])])
 contacts.append(row);bone_ref[i]={b.name:np.array(b.matrix) for b in r.pose.bones}
 if i%10==0:
  reference[i]={}
  for n in protected:
   q,f=gk.world_mesh(bpy.data.objects[n]);reference[i][n]=hashlib.sha256(q.tobytes()+f.tobytes()).hexdigest()
 if i%30==0:print('## R19 reopened audit frame',240+i,flush=True)
assert replay<1e-5,('Native replay mismatch',replay)
bpy.ops.wm.open_mainfile(filepath=str(source));source_actions=hashes();assert all(saved_actions.get(n)==h for n,h in source_actions.items()),'Source action changed';r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];err=0.
for i in range(121):
 original=(i%120)/2;bpy.context.scene.frame_set(int(original),subframe=original-int(original));bpy.context.view_layer.update()
 for b in r.pose.bones:err=max(err,float(np.abs(np.array(b.matrix)-bone_ref[i][b.name]).max()))
 if i in reference:
  for n,h in reference[i].items():
   q,f=gk.world_mesh(bpy.data.objects[n]);assert hashlib.sha256(q.tobytes()+f.tobytes()).hexdigest()==h,('Appearance/action changed',n,i)
assert err<1e-5,('Whole walk joint change',err)
report=dict(status='PROPOSED complete walk; visual review pending',candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),source=str(source),source_sha256=cp.sha_file(source),raw_sha256=cp.sha_file(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/native_v3/native_samples.npz')),native_samples=121,source_interval=[0,60],source_fps=30,review_interval=[240,360],review_fps=60,replay_error_m=replay,bone_error=err,source_actions_preserved=len(source_actions),protected_surface_frames=list(reference),maximum_step_m=float(np.linalg.norm(np.diff(raw,axis=0),axis=2).max()),native_wrap_gap_m=float(np.linalg.norm(raw[0]-raw[-1],axis=1).max()),motion_m=float(np.linalg.norm(raw-raw[0],axis=2).max()),contact_samples=contacts,limits=['Whole-frame cloth and half-original-frame joint coverage; no continuous-time containment certificate.','No loop closure/filtering; exact native cloth retained.','Original body/grip/appearance protected. Source endpoint cadence retained, no new joint poses.','No sprite export, install, game/desktop or author motion approval.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R19 saved audit',json.dumps({k:v for k,v in report.items() if k!='contact_samples'}),flush=True)
bpy.ops.wm.open_mainfile(filepath=str(candidate));s=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,direction in [('quarter',Vector((3,-4,.16))),('side',Vector((4,0,.16)))]:
 folder=out/name;folder.mkdir();cam=gk.ensure_camera('R19 walk '+name);target=Vector((0,.035,1.04));cam.location=target+direction;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
 for i,frame in enumerate(range(240,361,2)):
  s.frame_set(frame);bpy.context.view_layer.update();gk.render_png(cam,folder/f'frame_{i:03d}.png',(520,560))
  if i%15==0:print('## R19 render',name,i,'/60',flush=True)
 (folder/'receipt.json').write_text(json.dumps(dict(candidate_sha256=cp.sha_file(candidate),frames=list(range(240,361,2)),fps=30,samples=4,dimensions=[520,560]),indent=2))
print('## R19 complete render',flush=True)
