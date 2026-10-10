"""Reopen the complete carry walk, verify equipped playback and render the cycle."""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(exist_ok=False,parents=True);candidate=Path(bpy.data.filepath)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/animation_review/motion_safety_r16'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
from guard import require,constraints,matrix_values
source=Path('C:/CodexArtBackups/lord-varangian/compact_carry_r22/fitted_v3/Lord_Compact_Carry_R22_Fitted.blend');fit=json.loads((candidate.parent/'fit.json').read_text());require(cp.sha_file(candidate)==fit['candidate_sha256'],'Candidate hash changed')
cal=json.loads(Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json').read_text());chest=fit['chest'];changed={n for side in ['r','l'] for n in cal['native']['arm_'+side]['bones']}
def actions():
 result={}
 for a in bpy.data.actions:
  h=hashlib.sha256()
  for fc in cp.action_curves(a):
   h.update((fc.data_path+':'+str(fc.array_index)).encode())
   for key in ['co','handle_left','handle_right']:
    v=np.empty(len(fc.keyframe_points)*2,dtype=np.float64);fc.keyframe_points.foreach_get(key,v);h.update(v.tobytes())
   h.update(str([k.interpolation for k in fc.keyframe_points]).encode())
  result[a.name]=h.hexdigest()
 return result
def raw():
 result={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  h=hashlib.sha256();v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);h.update(v.tobytes());loop=np.empty(len(o.data.loops),dtype=np.int32);o.data.loops.foreach_get('vertex_index',loop);h.update(loop.tobytes());h.update(str([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]).encode());h.update(str([m.name if m else None for m in o.data.materials]).encode());h.update(str([p.material_index for p in o.data.polygons]).encode())
  for layer in o.data.uv_layers:
   uv=np.empty(len(layer.data)*2);layer.data.foreach_get('uv',uv);h.update(uv.tobytes())
  result[o.name]=h.hexdigest()
 return result
ca=actions();cr=raw();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cs={p.name:constraints(p) for p in rig.pose.bones};crests={b.name:matrix_values(b.matrix_local) for b in rig.data.bones}
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];r22chest=rig.pose.bones[chest].matrix.copy();local_palms={side:r22chest.inverted()@rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side]) for side in ['r','l']};local_mace=(rig.matrix_world@r22chest).inverted()@bpy.data.objects['Lord_Mace'].matrix_world
require(cr==raw(),'Model geometry/weights/material/UV changed');sa=actions();require(all(ca.get(n)==h for n,h in sa.items()),'Original action changed');require(cs=={p.name:constraints(p) for p in rig.pose.bones} and crests=={b.name:matrix_values(b.matrix_local) for b in rig.data.bones},'Native protection changed')
rig.animation_data.action=bpy.data.actions[fit['source_action']];baseline={}
for i in range(241):
 f=240+i*.5;s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 baseline[i]=dict(body={p.name:np.array(p.matrix) for p in rig.pose.bones if p.name not in changed and not p.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))},fingers={p.name:matrix_values(p.matrix_basis) for p in rig.pose.bones if p.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))},cape=cp.digest(gk.world_mesh(bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'])[0].tolist()))
print('## R23 baseline whole cycle captured',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(candidate));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[];max_grip=0.;max_angle=0.;max_mace=0.;max_body=0.;previous=None;maxstep=0.;controls={n for side in ['r','l'] for n in cal['native']['arm_'+side]['setup']['controls'].values()}
for i in range(241):
 f=240+i*.5;s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();br=baseline[i]
 for n,m in br['body'].items():max_body=max(max_body,float(np.max(np.abs(np.array(rig.pose.bones[n].matrix)-m))))
 require(all(matrix_values(rig.pose.bones[n].matrix_basis)==v for n,v in br['fingers'].items()),'Finger pose changed at'+str(f))
 require(cp.digest(gk.world_mesh(bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'])[0].tolist())==br['cape'],'Native cape replay changed')
 for n in controls:
  p=rig.pose.bones[n]
  for c in p.constraints:
   if c.type=='LIMIT_ROTATION':require(all(getattr(c,'min_'+a)-1e-6<=p.rotation_euler[j]<=getattr(c,'max_'+a)+1e-6 for j,a in enumerate('xyz')),'Raw native bound exceeded')
 for side in ['r','l']:
  actual=rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side]);goal=rig.pose.bones[chest].matrix@local_palms[side];max_grip=max(max_grip,(actual.translation-goal.translation).length*1000);max_angle=max(max_angle,math.degrees(actual.to_quaternion().rotation_difference(goal.to_quaternion()).angle)%360)
 target=rig.matrix_world@rig.pose.bones[chest].matrix@local_mace;actual=bpy.data.objects['Lord_Mace'].matrix_world;max_mace=max(max_mace,float(np.max(np.abs(np.array(target)-np.array(actual)))))
 quats={n:rig.pose.bones[n].matrix.to_quaternion() for n in controls}
 if previous:maxstep=max(maxstep,max(math.degrees(2*math.acos(min(1,abs(q.normalized().dot(previous[n].normalized()))))) for n,q in quats.items()))
 previous={n:q.copy() for n,q in quats.items()}
 if i%2==0:
  cv,cf=gk.world_mesh(bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay']);tree=BVHTree.FromPolygons(cv,cf,all_triangles=True);contacts={}
  for n in ['Male_Peasant_Arms','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_Mace']:
   av,af=gk.world_mesh(bpy.data.objects[n]);contacts[n]=len(tree.overlap(BVHTree.FromPolygons(av,af,all_triangles=True)))
  rows.append(dict(frame=f,cape_contacts=contacts))
 if i%60==0:print('## R23 saved equipped audit',f,'grip mm',max_grip,flush=True)
require(max_body<2e-6,'Protected walking body changed');require(max_grip<.1,'Between-key grip failed');require(max_mace<2e-5,'Between-key mace drift');require(maxstep<1,'Between-key arm step failed')
report=dict(status='PROPOSED complete walk; author review pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),samples=241,interval=[240,360],fps=60,body_error=max_body,grip_error_mm=max_grip,mace_matrix_error=max_mace,arm_step_deg_per_half_native_frame=maxstep,source_actions_preserved=len(sa),raw_model_preserved=True,native_constraints_preserved=True,finger_poses_preserved=True,cape_replay_exact=True,cape_contacts=rows,limits=['Original native cape replay reused, not a new solve.','Existing shoulder/chest intersections and hand/bracer seams remain open.','No continuous-time collision/containment certificate, no sprite export or game install.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R23 saved audit complete',flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.14))),('quarter',Vector((3,-4,.14))),('side',Vector((4,0,.14)))]:
 folder=out/name;folder.mkdir();cam=gk.ensure_camera('R23 complete walk '+name);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
 for i,f in enumerate(range(240,360,2)):
  s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,folder/f'frame_{i:03d}.png',(520,560))
  if i%20==0:print('## R23 render',name,i,'/60',flush=True)
print('## R23 complete three-angle30fps walking preview',flush=True)
