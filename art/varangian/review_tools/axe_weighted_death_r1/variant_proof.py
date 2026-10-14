import bpy,sys,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from variants import configure,apply
p=read('fit_receipt.json');assert sha(O/p['candidate'])==p['candidate_sha256'];c=read('native_checks.json');assert c['ready_for_visual'];bpy.ops.wm.open_mainfile(filepath=str(O/p['candidate']),load_ui=False);spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480,4);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.resolution_x=480;sc.render.resolution_y=384;effects=configure();folder=O/'variant_proof';folder.mkdir(exist_ok=False)
for variant in ['disease','melee']:
 for name in ['game','side']:
  cam=c['framing'][name];bpy.data.objects[TURN].rotation_euler.z=math.radians(cam['angle']);focus=Vector(cam['focus']);a=math.radians(cam['elevation']);sc.camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=cam['ortho_scale'];sc.frame_set(100);apply(effects,variant);comp.shot(folder/f'{variant}_{name}.png');assert all(o.hide_render==(variant=='disease') for o in effects)
write('variant_proof_receipt.json',{'candidate_sha256':p['candidate_sha256'],'frame':100,'images':{f.name:sha(f) for f in folder.glob('*.png')}})
