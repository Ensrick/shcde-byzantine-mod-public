import bpy,sys,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
p=read('fit_receipt.json');assert sha(O/p['candidate'])==p['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(O/p['candidate']),load_ui=False);spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480,4);sc=bpy.context.scene;sc.render.resolution_x=480;sc.render.resolution_y=384;sc.cycles.device='CPU';folder=O/'impact_proof';folder.mkdir(exist_ok=False)
for view,yaw,elev in [('game',45,30),('side',90,12)]:
 bpy.data.objects[TURN].rotation_euler.z=math.radians(yaw);focus=Vector((0,-.45,.70));a=math.radians(elev);sc.camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.6
 for f in [20,27,30,31,32,48,100,162]:sc.frame_set(f);bpy.context.view_layer.update();comp.shot(folder/f'{view}_{f:03}.png')
write('impact_proof_receipt.json',{'candidate_sha256':p['candidate_sha256'],'images':{f.name:sha(f) for f in folder.glob('*.png')},'scope':'Focused impact/settle crops; complete framing reviewed in full native banks.'})
