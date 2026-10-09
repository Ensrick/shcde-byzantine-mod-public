"""Native production-material multi-angle outfit and scabbard inspection."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(600,8);sc=bpy.context.scene;device=review_device(sc);sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
dependencies=[Path(comp.__file__),Path(comp.rs.__file__),ROOT/'art/hoplite/sprites/sprite_config.json',Path(__file__).resolve(),Path(__file__).resolve().parent/'common.py'];before={p.relative_to(ROOT).as_posix():sha(p) for p in dependencies}
bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Overnight ladder preview only'].hide_render=True;turn=bpy.data.objects['Shared_Humanoid_Height'];records=[]
for view,facing in [('front',3),('left',1),('rear',7),('left_quarter',2),('right',5),('sheath_left',1),('sheath_quarter',2),('sheath_rear_quarter',0),('rear_cloak_diagnostic',7)]:
 turn.rotation_euler.z=math.radians((3-facing)*45)
 for f in (0,72):
  if view=='rear_cloak_diagnostic':
   for o in sc.objects:
    if 'Shield' in o.name:o.hide_render=True
  sc.frame_set(f);bpy.context.view_layer.update();focus=Vector((0,0,1.18));ortho=2.8
  if view.startswith('sheath_'):
   gear=[bpy.data.objects[n] for n in ('Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension')]
   points=[o.matrix_world@Vector(c) for o in gear for c in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box]
   focus=Vector([(min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)]);ortho=1.4
  angle=math.radians(10);sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=ortho
  folder=OUT/'angles'/view;folder.mkdir(parents=True,exist_ok=True);p=folder/f'{f:03}.png';assert not p.exists();comp.shot(p);records.append(dict(view=view,frame=f,file=str(p),sha256=sha(p),focus=list(focus),ortho_scale=ortho))
after={p.relative_to(ROOT).as_posix():sha(p) for p in dependencies};assert before==after,'Renderer dependencies changed during fitting views'
record('angles_receipt.json',dict(candidate_sha256=r['candidate_sha256'],samples=records,render_device=device,renderer_dependencies=before,dependencies_unchanged=True,limits='Static two-phase fitting views; rear cloak diagnostic hides shield only in memory and is explicitly labeled. Complete equipped clips separately required.'))
print('ANGLES_READY',flush=True)
