import sys
"""Whole-arm peak phases, including separately labelled unobstructed views."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_adjustment_idles_r2'/sys.argv[-1]
r=json.loads((O/'build_receipt.json').read_text(encoding='utf-8'));assert hashlib.sha256((O/'candidate.blend').read_bytes()).hexdigest()==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(O/'candidate.blend'),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4);sc=bpy.context.scene;sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera;sc.render.resolution_x=420;sc.render.resolution_y=480;folder=O/'proof_r2';folder.mkdir(exist_ok=False)
hide=[bpy.data.objects[n] for n in ['Varangian_Core_sword_shield_Shield','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']]
hide += list(bpy.data.objects['Varangian_Core_sword_shield_Shield'].children_recursive)
initial={o.name:o.hide_render for o in hide}
for f in [0,18,26,40]:
 for name,facing in [('front',3),('quarter',2),('side',1)]:
  sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.88));a=math.radians(8);camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=2.5
  for diagnostic in [False,True]:
   for o in hide:o.hide_render=True if diagnostic else initial[o.name]
   bpy.context.view_layer.update();comp.shot(folder/f'{name}_{f:03d}_{"diagnostic" if diagnostic else "equipped"}.png')
for o in hide:o.hide_render=initial[o.name]
print('FIDGET_ARM_PROOFS_COMPLETE',flush=True)

(O/'proof_r2_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'hidden_in_diagnostic':[o.name for o in hide],'reason':'Native shield base plus every parented paint descendant hidden together; earlier proof left paint child visible. Actual saved candidate untouched.'},indent=2),encoding='utf-8')
