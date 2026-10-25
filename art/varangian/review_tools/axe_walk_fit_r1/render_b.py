"""Complete native game,quarter,side bank, including the actual closing pose."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest_b.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
assert not json.loads((S/'native_checks_b.json').read_text())['failures']
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(384,6)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True;sc.render.resolution_x=320;sc.render.resolution_y=384;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];rows={}
for view,facing,elev,scale in [('game',2,30,2.6),('quarter',4,12,2.35),('side',5,10,2.35)]:
    folder=M/'frames_b'/view;folder.mkdir(parents=True,exist_ok=False);files={}
    for f in range(61):
        sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.88));angle=math.radians(elev);sc.camera.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=scale;bpy.context.view_layer.update()
        p=folder/f'{f:03}.png';comp.shot(p);files[p.name]=sha(p)
        if f%15==0:print('WALK_RENDER',view,f,flush=True)
    rows[view]=dict(files=files,facing=facing,elevation=elev,ortho_scale=scale)
record('render_receipt_b.json',dict(candidate_sha256=x['candidate_sha256'],views=rows,resolution=[320,384],fps=30,frames=[0,60],unique_loop_frames=60,production_renderer_sha256=sha(R/'art/varangian/composite_review/render.py')))
print('WALK_RENDER_COMPLETE',flush=True)
