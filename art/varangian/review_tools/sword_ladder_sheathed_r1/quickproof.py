"""Internal native game/side phase renders before full review; not acceptance."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(400,6);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False
bpy.data.objects['Ground'].hide_render=True
fit=json.loads((OUT/'camera_fit.json').read_text());assert fit['candidate_sha256']==r['candidate_sha256']
turn=bpy.data.objects['Shared_Humanoid_Height'];records=[]
for view in ('game','side'):
    v=fit['views'][view];turn.rotation_euler.z=math.radians((3-v['facing'])*45)
    focus=Vector(v['focus']);angle=math.radians(v['elevation_deg']);sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)))
    sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=v['ortho_scale']
    folder=OUT/'quickproof'/view;folder.mkdir(parents=True,exist_ok=True)
    for f in (0,36,72,108,144):
        p=folder/f'{f:03}.png';assert not p.exists(),'Preserve diagnostic frames'
        sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p)
        records.append(dict(view=view,frame=f,file=str(p),sha256=sha(p)))
record('quickproof_receipt.json',dict(candidate_sha256=r['candidate_sha256'],frames=records,coverage='Only 5 phases in 2 views. Internal diagnostic, not full clip inspection or author approval.'))
