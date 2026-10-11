"""Attach the reset arm rig and rigid mace without changing the fitted surfaces.

This is a model binding check, not approval of a new walking/cape animation.
"""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(own),str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import guard,gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
source=Path(bpy.data.filepath);fit=json.loads((source.parent/'fit.json').read_text());reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());assert cp.sha_file(source)==fit['candidate_sha256']
audit=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/audit_v4/audit.json').read_text());assert audit['candidate_sha256']==fit['candidate_sha256'];assert all(v==0 for d in audit['forearm_contacts'].values() for v in d.values()),'Equipped forearm/bracer collision: do not promote'
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace'];bracers=[bpy.data.objects['Lord_R26_Rigid_Bracer_'+side] for side in ['l','r']];objects=[arm,mace]+bracers
before={o.name:gk.world_mesh(o)[0] for o in objects}
def parent_keep(ob,parent,bone):
 keep=ob.matrix_world.copy();ob.parent=parent;ob.parent_type='BONE';ob.parent_bone=bone;ob.matrix_world=keep;bpy.context.view_layer.update()
parent_keep(rig,body,'spine_03');parent_keep(mace,rig,'hand_r')
errors={o.name:float(np.max(np.linalg.norm(gk.world_mesh(o)[0]-before[o.name],axis=1))) for o in objects};assert max(errors.values())<2e-5,errors
rig['R26_BODY_RIG']=body.name;rig['R26_ARM_GUARD']=str(own/'guard.py');rig['R26_REVIEW_STATUS']='PROPOSED original-arm model reset; action/cape author review pending';rig['R26_WRIST_POLICY']='Source neutral. Pose shoulders/elbows/forearm pronation, never bend or stretch hand to reach a haft.'
rig['R26_SOURCE_FRAME']='Quaternius Male_Peasant.gltf original bind/mesh/weights; UAL2 Idle_Shield_Loop frozen finger preset'
base_relative={side:(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_'+side].matrix).copy() for side in ['l','r']};binding=[]
for frame in range(240,361,5):
 s.frame_set(frame);bpy.context.view_layer.update();result=guard.source_guard(rig,arm,reset)
 assert rig.parent==body and rig.parent_type=='BONE' and rig.parent_bone=='spine_03';assert mace.parent==rig and mace.parent_type=='BONE' and mace.parent_bone=='hand_r'
 scale=rig.matrix_world.to_scale();assert max(abs(float(v)-.93) for v in scale)<2e-5,('Nonuniform/new arm scale',frame,list(scale))
 delta={side:float(np.max(np.abs(np.array(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_'+side].matrix)-np.array(base_relative[side])))) for side in ['l','r']};assert max(delta.values())<2e-5,(frame,delta)
 binding.append(dict(frame=frame,relative_grip_matrix_error=delta,wrists=result['wrist_delta_from_original_bind_deg']))
s.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_R26_Original_Arms_Bound.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
fit.update(source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),status='PROPOSED bound original-arm reset; cape deliberately hidden; author model review pending');(out/'fit.json').write_text(json.dumps(fit,indent=2))
(out/'binding.json').write_text(json.dumps(dict(candidate=str(candidate),candidate_sha256=fit['candidate_sha256'],equipped_input_audit=str(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/audit_v4/audit.json')),native_parents={rig.name:[body.name,'spine_03'],mace.name:[rig.name,'hand_r']},parent_change_surface_error_m=errors,old_walk_binding_samples=binding,coverage='25 torso-follow samples preserve source neutral wrists and relative two-hand grip; not a newly authored/full-action visual acceptance or cape simulation.'),indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R26 bound original arms '+name);target=__import__('mathutils').Vector((0,-.05,1.12));cam.location=target+__import__('mathutils').Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.23;gk.render_png(cam,out/(name+'.png'),(800,800));print('## R26 bound model view',name,flush=True)
for side in ['l','r']:
 cam=gk.ensure_camera('R26 bound original wrist '+side);target=(rig.matrix_world@rig.pose.bones['hand_'+side].matrix@Matrix(fit['palms'][side]['local'])).translation;cam.location=target+__import__('mathutils').Vector((3,-4,.7) if side=='l' else (-3,-4,.7));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.46;gk.render_png(cam,out/('wrist_'+side+'.png'),(800,800));print('## R26 bound wrist view',side,flush=True)
