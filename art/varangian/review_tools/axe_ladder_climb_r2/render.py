"""Production three-angle climb and compact right-hip direction proofs."""
import bpy,sys,math,json,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
proof='proof' in sys.argv;x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py')
comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480 if proof else 320,6)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.compression=35
comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);bpy.data.objects['Ground'].hide_render=True
turn=bpy.data.objects['Shared_Humanoid_Height'];views=[('game',2,30,3.25),('quarter',4,15,3.05),('side',1,15,3.05)]
if proof:views=[('right_hip',1,10,1.2),('front_hip',3,10,1.2),('top_hip',3,80,1.1)]
files={};cameras={};M.mkdir(parents=True,exist_ok=True)
for name,facing,elev,scale in views:
    turn.rotation_euler.z=math.radians((3-facing)*45);angle=math.radians(elev)
    folder=M/('proofs' if proof else 'frames')/name;folder.mkdir(parents=True,exist_ok=True);files[name]={}
    for f in ([0,36,72] if proof else range(145)):
        sc.frame_set(f);bpy.context.view_layer.update()
        focus=(bpy.data.objects[x['axe']].matrix_world@Vector((0,0,.47))) if proof else Vector((0,-.28,1.35))
        sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=scale
        p=folder/f'{f:03}.png';assert not p.exists();comp.shot(p);files[name][p.name]=sha(p)
        if f%36==0:print('RIGHT_CARRY_RENDER',name,f,flush=True)
    cameras[name]=dict(facing=facing,elevation_deg=elev,ortho_scale=scale,focus='axe neck per frame' if proof else [0,-.28,1.35])
receipt=dict(candidate_sha256=x['candidate_sha256'],files=files,cameras=cameras,folders={n:n for n in files},resolution=[480,480] if proof else [320,320],fps=30,cycles_samples=6,ground_hidden=True,production_renderer_sha256=sha(R/'art/varangian/composite_review/render.py'),author_review='pending')
record('proof_receipt.json' if proof else 'selected_render_receipt.json',receipt)
print('RIGHT_CARRY_RENDER_COMPLETE',flush=True)
