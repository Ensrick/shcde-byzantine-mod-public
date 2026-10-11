"""Nonintegrated sagittal neck auditions; source coordinates, native fixed lengths."""
from pathlib import Path
import bpy,json,sys,numpy as np,math,hashlib
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent.parent/'design_r74')]
import idle as old
S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text())
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
r=bpy.data.objects[S['assembly']['actor_rig']];head=bpy.data.objects['CC0_Head_Only'];base=np.array([v.co[:] for v in head.data.vertices]);bases={n:p.matrix_basis.copy() for n,p in r.pose.bones.items()}
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,8);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';s.render.engine='CYCLES'
keep={'CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Mameluke_R88_Cataphract_R83_Full_Original_Torso'}
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
cam=old.gk.ensure_camera('R93 pose-only source-neck side proof');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit');O.mkdir(parents=True,exist_ok=True)
old.gk.aim_camera(cam,(0,-.315,2.04),(1,0,-.02),.57)
def body_points(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();ids=sorted({i for p in m.polygons for i in p.vertices});v=np.array([o.matrix_world@m.vertices[i].co for i in ids]);e.to_mesh_clear();return v
body_before=body_points(bpy.data.objects['Mameluke_R88_Cataphract_R83_Full_Original_Torso'])
rows=[]
for key,undo_stretch,neckupright,headupright in [('r92_baseline',False,False,False),('original_neck_original_pose',True,False,False),('original_neck_upright_axis',True,True,False),('original_neck_upright_axis_level_head',True,True,True)]:
 for n,m in bases.items():r.pose.bones[n].matrix_basis=m
 for i,v in enumerate(head.data.vertices):v.co=base[i]
 if undo_stretch:
  for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):head.data.vertices[i].co=p
 head.data.update();bpy.context.view_layer.update()
 before_head=r.matrix_world@r.pose.bones['Head'].matrix;before_neck=r.matrix_world@r.pose.bones['neck_01'].matrix;old_pos=before_head.translation.copy()
 if neckupright:
  n=r.pose.bones['neck_01'];d=(r.matrix_world.to_3x3()@(n.tail-n.head)).normalized();a=-math.atan2(-d.y,d.z)
  rot=Matrix.Rotation(a,4,'X');world=before_neck.copy();world=Matrix.Translation(world.translation)@rot@Matrix.Translation(-world.translation)@world;n.matrix=r.matrix_world.inverted()@world;bpy.context.view_layer.update()
  h=r.pose.bones['Head'];world=h.matrix.copy();newpos=(r.matrix_world@world).translation
  target=before_head.copy();target.translation=newpos
  if headupright:
   d=before_head.to_3x3().col[1].normalized();ah=-math.atan2(-d.y,d.z);target=Matrix.Translation(newpos)@Matrix.Rotation(ah,4,'X')@Matrix.Translation(-newpos)@target
  h.matrix=r.matrix_world.inverted()@target;bpy.context.view_layer.update()
 q=O/(key+'.png');assert not q.exists();old.gk.render_png(cam,q,(560,560));now=r.matrix_world@r.pose.bones['Head'].matrix;body_now=body_points(bpy.data.objects['Mameluke_R88_Cataphract_R83_Full_Original_Torso'])
 rows.append(dict(key=key,path=str(q),head_origin_delta=list(now.translation-old_pos),neck_basis=np.array(r.pose.bones['neck_01'].matrix_basis).tolist(),head_basis=np.array(r.pose.bones['Head'].matrix_basis).tolist(),body_max_abs_coordinate_change=float(np.max(np.abs(body_now-body_before))),neck_length=r.pose.bones['neck_01'].length,head_length=r.pose.bones['Head'].length,source_neck_restored=undo_stretch,native_only=True))
 print('## pose audition',key,json.dumps(rows[-1]),flush=True)
(H/'pose_trials.json').write_text(json.dumps(dict(source=S['scene'],source_sha256=S['scene_sha256'],rows=rows,scope='Diagnostic only; no native saves. Plain source head mask remains incomplete. No motion claim or acceptance.'),indent=2))
