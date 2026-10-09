"""Bounded native cloth-tail diagnostic, separate from complete review banks."""
import bpy,sys,json,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());assert ACTION=='climb' and sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,6)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];sc.camera.animation_data_clear();sc.camera.parent=None;bpy.data.objects['Ground'].hide_render=True
sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
frames=[0,1,96,108,120,132,138,143,144];paths=[]
for view,angle,elev in [('game',45,30),('side',90,15),('back',180,15)]:
 turn.rotation_euler.z=math.radians(angle);focus=Vector((0,-.5,1.5));a=math.radians(elev)
 sc.camera.location=focus+Vector((0,-6*math.cos(a),6*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.9
 for f in frames:
  p=OUT/f'cloth_proof_{view}_{f:03}_{r["candidate_sha256"][:8]}.png';assert not p.exists(),'Do not mix or overwrite previous proof frames'
  sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p);paths.append(p.name)
record('cloth_proof_receipt.json',dict(candidate_sha256=r['candidate_sha256'],frames=frames,views=['game','side','back'],paths=paths,cloth_hidden=False,shadow_hidden=True,limits='Nine native phases per view, frozen cloth visible. Tail diagnostic only; actual full native contact and complete action views remain mandatory. No playback or author approval.'))
