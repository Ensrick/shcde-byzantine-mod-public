"""Rigidly seat the forearm armour about its strap/forearm axis; no mesh warp."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(Path(__file__).parent),str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint,guard
source=Path(bpy.data.filepath);fit=json.loads((source.parent/'fit.json').read_text());assert cp.sha_file(source)==fit['candidate_sha256'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());s=bpy.context.scene;s.frame_set(240);rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];guard.source_guard(rig,arm,reset)
targets={}
for n in ['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard']:
 v,t=gk.world_mesh(bpy.data.objects[n]);targets[n]=BVHTree.FromPolygons(v,t,all_triangles=True)
report={}
for side in ['l','r']:
 ob=bpy.data.objects['Lord_R26_Rigid_Bracer_'+side];original=ob.matrix_world.copy();lo=rig.pose.bones['lowerarm_'+side];pivot=rig.matrix_world@lo.head;axis=(rig.matrix_world.to_3x3()@(lo.tail-lo.head)).normalized();tests=[];best=None
 for degrees in [0]+[sign*d for d in range(10,181,10) for sign in [1,-1]]:
  T=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(degrees),4,axis)@Matrix.Translation(-pivot);ob.matrix_world=T@original;bpy.context.view_layer.update();v,t=gk.world_mesh(ob);tree=BVHTree.FromPolygons(v,t,all_triangles=True);contacts={n:len(tree.overlap(q)) for n,q in targets.items()};total=sum(contacts.values());tests.append(dict(degrees=degrees,contacts=contacts))
  score=(total,abs(degrees))
  if best is None or score<best[0]:best=(score,degrees,ob.matrix_world.copy())
  if total==0:break
 assert best[0][0]==0,('No safe rigid bracer orientation',side,tests);ob.matrix_world=best[2];report[side]=dict(degrees=best[1],tests=tests);print('## R26 rigid bracer seat',side,best[1],flush=True)
guard.source_guard(rig,arm,reset);candidate=out/'Lord_R26_Original_Arms_Fitted.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);fit.update(previous_candidate=str(source),previous_sha256=fit['candidate_sha256'],candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),source=reset['candidate'],rigid_bracer_seating=report);(out/'fit.json').write_text(json.dumps(fit,indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d,scale,target in [('front',(0,-4,.1),1.23,(0,-.05,1.12)),('quarter',(3,-4,.1),1.23,(0,-.05,1.12)),('left_side',(4,0,.1),1.23,(0,-.05,1.12)),('wrist_l',(3,-4,.7),.46,tuple(np.array(rig.matrix_world@rig.pose.bones['hand_l'].matrix)@np.array(fit['palms']['l']['local']))),('wrist_r',(-3,-4,.7),.46,tuple(np.array(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@np.array(fit['palms']['r']['local'])))]:
 if name.startswith('wrist'):target=np.array(target)[:3,3]
 cam=gk.ensure_camera('R26 fitted original arms '+name);target=Vector(target);cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;gk.render_png(cam,out/(name+'.png'),(660,660));print('## R26 fitted original arm view',name,flush=True)
