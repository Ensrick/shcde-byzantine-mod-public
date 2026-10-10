"""Transfer the complete protected walk action, not raw per-joint edits."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,render_sprites as rs,game_team_tint,compare_preservation as cp
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');out=root/'prepared_v1';assert not out.exists();out.mkdir(parents=True)
current=Path(bpy.data.filepath);assert cp.sha_file(current)=='8c0221ba856f0ce71d53eb33532099bb0debb223e0cff44fc4c4fa69ddcd7fc6'
walk=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Walk.blend');assert cp.sha_file(walk)=='c41f0733dd575f0219eaa89114f5d6d015146a406b7b23c7e2ad84110737e18e'
def ah():return {a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
before=ah();bpy.ops.wm.open_mainfile(filepath=str(walk));r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];action_name=r.animation_data.action.name;slot=r.animation_data.action_slot.identifier;reference=[];arms=[];mace=[]
for i in range(121):
 f=i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();reference.append({b.name:np.array(b.matrix) for b in r.pose.bones});arms.append(gk.world_mesh(bpy.data.objects['Male_Peasant_Arms'])[0]);mace.append(gk.world_mesh(bpy.data.objects['Lord_Mace'])[0])
bpy.ops.wm.open_mainfile(filepath=str(current))
with bpy.data.libraries.load(str(walk),link=False) as (available,loaded):loaded.actions=[action_name]
action=loaded.actions[0];action.name='Lord R19 protected armed walk';action.use_fake_user=True;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];r.animation_data.action=action;r.animation_data.action_slot=next(s for s in action.slots if s.identifier==slot)
for a in bpy.data.actions:a.use_fake_user=True
# Timing remains the original0-60/30fps. No new pose keys/limits/finger changes.
sc=bpy.context.scene;sc.frame_start=0;sc.frame_end=60;sc.render.fps=30
errors=dict(bones=0.,arms=0.,mace=0.);frames=[]
for i in range(121):
 f=i/2;sc.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 for b in r.pose.bones:errors['bones']=max(errors['bones'],float(np.abs(np.array(b.matrix)-reference[i][b.name]).max()))
 for n,ref,key in [('Male_Peasant_Arms',arms[i],'arms'),('Lord_Mace',mace[i],'mace')]:
  v,t=gk.world_mesh(bpy.data.objects[n]);assert v.shape==ref.shape;(errors.__setitem__(key,max(errors[key],float(np.linalg.norm(v-ref,axis=1).max()))))
assert errors['bones']<1e-5,errors
assert errors['arms']<1e-5,errors
# Mace differences are retained diagnostic information; never reposition fingers.
assert all(ah().get(n)==h for n,h in before.items()),'Original action changed'
# Build a walking-rest pattern from the accepted cloth shape using full chest transform.
sc.frame_set(0);bpy.context.view_layer.update();Twalk=r.matrix_world@r.pose.bones['spine_03'].matrix
current_mesh=bpy.data.objects['Lord_R18_Idle_Native_Cloth_Replay'];current_mesh.hide_render=True;current_mesh.hide_set(True)
# Original static R16 scaffold, still present, follows the chest natively.
old=bpy.data.objects['Lord_R16_Close_Back_Cloak'];old.hide_render=False;old.hide_set(False)
pattern=old.data.copy();ob=old.copy();ob.data=pattern;ob.name='Lord_R19_Walk_Pattern';sc.collection.objects.link(ob);old.hide_render=True;old.hide_set(True)
sc.frame_set(0);bpy.context.view_layer.update();solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;v,t=gk.world_mesh(ob);solid.show_viewport=True
faces=np.array([tuple(p.vertices) for p in ob.data.polygons]);assert len(v)==1073
np.savez_compressed(out/'initial.npz',positions=v,faces=faces,pins=np.arange(37))
candidate=out/'Lord_Armed_Walk_R19_PREPARED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='PREPARED diagnostic; native walking cape pending',current_source=str(current),current_sha256=cp.sha_file(current),walk_source=str(walk),walk_sha256=cp.sha_file(walk),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),samples=121,source_times=[0,60],fps=30,action_name=action.name,preservation_error=errors,original_actions_preserved=len(before),notes=['Whole original walk action and native constraint/rest structure retained. No finger/body/joint/mesh edits.','Newer equipment kept; existing fitted scaffold is a pattern, not a moving-cloth result. Mace difference reported, not silently fitted.'])
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 preparation',json.dumps(report),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.render.film_transparent=False;sc.render.threads=2
for name,d in [('quarter',Vector((3,-4,.16))),('side',Vector((4,0,.16)))]:
 cam=gk.ensure_camera('R19 preparation '+name);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18;gk.render_png(cam,out/(name+'.png'),(520,560))
