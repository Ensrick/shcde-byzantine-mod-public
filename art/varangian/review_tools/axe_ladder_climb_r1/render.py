"""Production Cycles lighting; owned compact native-frame review."""
import bpy,sys,math,json,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
proof='proof' in sys.argv
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py')
comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(480 if proof else 320,6)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
sc.render.image_settings.compression=35
comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
bpy.data.objects['Ground'].hide_render=True
turn=bpy.data.objects['Shared_Humanoid_Height']
views=[('game',2,30,3.25),('quarter',2,15,3.05),('side',1,15,3.05)]
if proof:views += [('back',7,15,3.05),('hip',5,10,1.15),('hand',5,15,.65)]
cameras={};outputs={}
M.mkdir(parents=True,exist_ok=True)
for name,facing,elev,scale in views:
    turn.rotation_euler.z=math.radians((3-facing)*45)
    focus=Vector((0,-.28,1.35))
    if name=='hip':
        sc.frame_set(72);bpy.context.view_layer.update()
        focus=bpy.data.objects[x['axe']].matrix_world@Vector((0,0,.43))
    if name=='hand':
        sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
        focus=rig.matrix_world@((rig.pose.bones['hand_l'].head+rig.pose.bones['middle_02_l'].head)/2)
    angle=math.radians(elev);sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)))
    sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=scale
    cameras[name]=dict(facing=facing,elevation=elev,scale=scale,focus=list(focus))
    folder=M/('proofs' if proof else 'frames')/name;folder.mkdir(parents=True,exist_ok=True)
    frames=[0,72,144] if proof else list(range(145))
    outputs[name]={}
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update()
        if name in ['hip','hand']:
            focus=(bpy.data.objects[x['axe']].matrix_world@Vector((0,0,.43)) if name=='hip' else
                   rig.matrix_world@((rig.pose.bones['hand_l'].head+rig.pose.bones['middle_02_l'].head)/2))
            sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)))
            sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler()
        p=folder/f'{f:03}.png';assert not p.exists()
        comp.shot(p);outputs[name][p.name]=sha(p)
        if f%36==0:print('NATIVE_RENDER',name,f,flush=True)
record('proof_receipt.json' if proof else 'render_receipt.json',dict(candidate_sha256=x['candidate_sha256'],media_root=str(M),cameras=cameras,files=outputs,resolution=[sc.render.resolution_x,sc.render.resolution_y],cycles_samples=6,fps=30,ground_hidden=True,motion_blur=False,production_renderer_sha256=sha(R/'art/varangian/composite_review/render.py'),author_review='pending'))
print('NATIVE_REVIEW_RENDER_COMPLETE',flush=True)
