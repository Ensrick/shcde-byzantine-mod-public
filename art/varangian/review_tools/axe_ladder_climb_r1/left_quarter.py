"""Expose the belt axe throughout the climb from the opposite quarter."""
import bpy,sys,math,json,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());initial=json.loads((S/'render_receipt.json').read_text())
assert x['candidate_sha256']==initial['candidate_sha256']==sha(x['candidate'])
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py')
comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(320,6)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.compression=35
comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians(-45)
focus=Vector((0,-.28,1.35));elev=math.radians(15);sc.camera.location=focus+Vector((0,-6*math.cos(elev),6*math.sin(elev)))
sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=3.05
folder=M/'frames/left_quarter';folder.mkdir(parents=True,exist_ok=True);files={}
for f in range(145):
    sc.frame_set(f);bpy.context.view_layer.update();p=folder/f'{f:03}.png';assert not p.exists();comp.shot(p);files[p.name]=sha(p)
    if f%36==0:print('LEFT_AXE_CARRY_FRAME',f,flush=True)
selected={**initial,'cameras':dict(initial['cameras']),'files':dict(initial['files']),
          'folders':dict(game='game',quarter='left_quarter',side='side')}
selected['cameras']['quarter']=dict(facing=4,elevation=15,scale=3.05,focus=list(focus))
selected['files']['quarter']=files;selected['selection']='Opposite quarter exposes the proposed belt axe; initial right-quarter source receipt retained, obsolete raw frames disposable.'
record('selected_render_receipt.json',selected)
print('SELECTED_THREE_VIEWS_READY',flush=True)
