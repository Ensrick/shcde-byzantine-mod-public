"""Complete native production-color views in a new candidate-specific folder."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate'];assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
spec=importlib.util.spec_from_file_location('comp',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(400,6);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
fit=json.loads((FAILED/'camera_fit.json').read_text());proof='proof' in sys.argv
views=fit['views'];samples=[0,12,24,36,54,72,100,132,162] if proof else list(range(163))
for name,cam in views.items():
 folder=OUT/('proof' if proof else 'frames')/name;folder.mkdir(parents=True,exist_ok=True)
 assert not list(folder.glob('*.png')),'Do not mix stale native frames'
 bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians((3-cam['facing'])*45)
 focus=Vector(cam['focus']);elev=math.radians(cam['elevation_deg']);sc.camera.location=focus+Vector((0,-6*math.cos(elev),6*math.sin(elev)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=cam['ortho_scale']
 for f in samples:sc.frame_set(f);bpy.context.view_layer.update();comp.shot(folder/f'{f:03}.png')
record('proof_render_receipt.json' if proof else 'render_receipt.json',{'candidate_sha256':r['candidate_sha256'],'frames':samples,'views':views,'production_renderer_sha256':sha(Path(comp.__file__)),'resolution':[400,400],'samples':6,'device':'CPU','motion_blur':False,'author_review':'pending'})
