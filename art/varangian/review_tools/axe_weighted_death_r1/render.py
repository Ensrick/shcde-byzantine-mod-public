"""Complete native disease/melee frames; same body, only blood visibility differs."""
import bpy,sys,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
p=read('fit_receipt.json');C=O/p['candidate'];assert sha(C)==p['candidate_sha256'];check=read('native_checks.json');assert check['candidate_sha256']==sha(C) and check['ready_for_visual'] and not check['hard_failures'],'Actual saved check must pass before rendering'
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(320,4);sc.cycles.device='CPU';sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.use_motion_blur=False;sc.render.use_persistent_data=True;blood=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and 'blood' in o.name.lower()];assert [o.name for o in blood]==['Overnight melee blood pool'];records={}
for variant in ['disease','melee']:
 for o in blood:o.hide_render=variant=='disease'
 for view in ['game','quarter','side']:
  folder=O/'frames'/variant/view;folder.mkdir(parents=True,exist_ok=False);camera=check['framing'][view];bpy.data.objects[TURN].rotation_euler.z=math.radians(camera['angle']);focus=Vector(camera['focus']);a=math.radians(camera['elevation']);sc.camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=camera['ortho_scale']
  for f in range(163):sc.frame_set(f);bpy.context.view_layer.update();comp.shot(folder/f'{f:03}.png');print('NATIVE_DEATH',variant,view,f,flush=True)
  records[variant+'/'+view]={'candidate_sha256':sha(C),'frames':{f.name:sha(f) for f in sorted(folder.glob('*.png'))},'frame_count':163,'fps':30,'resolution':[320,320],'camera':camera,'blood_visible':variant=='melee'};write('render_receipt.json',records)
assert sha(C)==p['candidate_sha256'];print('ALL_NATIVE_DEATHS_RENDERED',978,flush=True)
