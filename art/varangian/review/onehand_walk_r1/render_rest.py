"""Approved rest (frame 1) at the review still cameras, for before/after comparison. Read-only on the source."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];ART=REV.parents[1];REPO=ART.parent
sys.path[:0]=[str(ART/'varangian/composite_review'),str(ART/'tools')];import render as comp
S=json.loads((H/'calibration.json').read_text())['scenes'][KEY];bpy.ops.wm.open_mainfile(filepath=str(REPO/S['path']));comp.setup_camera(360,16);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
turn=bpy.data.objects['Shared_Humanoid_Height'];out=H/'out'/f'{KEY}_approved_rest';out.mkdir(parents=True,exist_ok=True);sc.frame_set(1)
for n,face in [('front',3),('right',1),('rear',7),('left',5),('quarter',2),('left_front',4)]:
 theta=math.radians((3-face)*45);turn.rotation_euler.z=theta;focus=Vector((0,0,.95));a=math.radians(10);sc.camera.location=focus+Vector((0,-6*math.cos(a),6*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=420;sc.render.resolution_y=440;sc.camera.data.ortho_scale=2.75;bpy.context.view_layer.update();comp.shot(out/f'001_{n}.png')
print('REST_STILLS_READY',flush=True)
