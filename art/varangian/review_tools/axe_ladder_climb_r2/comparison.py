"""Matched before/after cameras for the requested side and blade-direction change."""
import bpy,sys,math,json,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());rows=[]
for label,path,digest in [('before',SOURCE,SOURCE_SHA),('after',Path(x['candidate']),x['candidate_sha256'])]:
    assert sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480,6)
    sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;bpy.data.objects['Ground'].hide_render=True
    comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.frame_set(0)
    for name,facing in [('front',3),('right',1)]:
        bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
        rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];focus=rig.matrix_world@rig.pose.bones['pelvis'].head+Vector((0,0,.05));angle=math.radians(12)
        sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=1.5
        p=M/'comparison'/f'{label}_{name}.png';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();comp.shot(p)
        rows.append(dict(path=str(p),sha256=sha(p),candidate_sha256=digest,label=label,view=name,frame=0,focus=list(focus),ortho=1.5,elevation=12))
record('comparison_receipt.json',rows)
