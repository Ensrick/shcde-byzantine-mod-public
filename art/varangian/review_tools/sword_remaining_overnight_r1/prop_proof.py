import bpy,sys,json,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,6)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];sc.camera.animation_data_clear();sc.camera.parent=None
for o in sc.objects:
 if 'cloak |' in o.name:o.hide_render=True
for view,angle,elev in [('game',45,30),('side',90,15),('back',180,15)]:
 turn.rotation_euler.z=math.radians(angle);focus=Vector((0,-.5,1.5));a=math.radians(elev)
 sc.camera.location=focus+Vector((0,-6*math.cos(a),6*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.9
 for f in (0,30,72,144):
  sc.frame_set(f);comp.shot(OUT/f'prop_proof_{view}_{f:03}_{r["candidate_sha256"][:8]}.png')
record('prop_proof_receipt.json',dict(candidate_sha256=r['candidate_sha256'],frames=[0,30,72,144],views=['game','side','back'],cloth_hidden=True,limits='Limited attachment diagnostic; fresh cloth and complete final views still required'))
