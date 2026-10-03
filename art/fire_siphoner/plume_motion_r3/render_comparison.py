"""Authentic matched Cloth comparison; camera follows Head to isolate flex."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(OLD),str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,fs_look,team_review_r22 as team
r=json.loads((HERE/'preview_receipt.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects['IB_Helmet10_plume'];pair=r['body_prop']
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=4;scene.cycles.use_denoising=True;team.apply('red')
for name in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if name in bpy.data.objects:bpy.data.objects[name].hide_render=True
ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']]);scene.frame_set(1)
def head():
 location,rotation,scale=(rig.matrix_world@rig.pose.bones[plume.parent_bone].matrix).decompose()
 return Matrix.LocRotScale(location,rotation,Vector((1,1,1)))
h0=head();center=Vector((0,.015,1.64))
cam=gk.three_quarter_camera(name='FS_R3_Head_Follow_Proof');gk.aim_camera(cam,center,(.65,-1,-.04),.60)
bpy.context.view_layer.update();assert cam.matrix_world.translation.length>20.
# Preserve the entire relative camera matrix, including roll. aim_camera alone
# keeps world-up and cannot stabilize a head rotating about the view direction.
camera_mount=h0.inverted()@cam.matrix_world.copy()
proof='--proof' in sys.argv;frames=(1,41,61,81,121) if proof else range(1,122,2)
for label,action in r['plume_actions'].items():
 ac.play(plume.data.shape_keys,bpy.data.actions[action]);folder=HERE/('proof_head_locked_v2' if proof else 'frames_head_locked_v2')/label;folder.mkdir(parents=True,exist_ok=True)
 for frame in frames:
  path=folder/f'{frame:03d}.png'
  if path.exists():continue
  scene.frame_set(frame);h=head();cam.matrix_world=h@camera_mount;assert max(abs(value) for row in ((h.inverted()@cam.matrix_world)-camera_mount) for value in row)<.0001;gk.render_png(cam,path,(360,400));print('R3 MATCHED PLUME',label,frame,flush=True)
print('MATCHED HELMET-STABILIZED COMPARISON FINISHED',flush=True)
