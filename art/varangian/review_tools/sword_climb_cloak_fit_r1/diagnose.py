import bpy,sys,json,math,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
def points(o,solid=True):
 mods=[m for m in o.modifiers if m.type=='SOLIDIFY']
 before=[m.show_viewport for m in mods]
 if not solid:
  for m in mods:m.show_viewport=False
 bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 v=[e.matrix_world@x.co for x in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear()
 for m,b in zip(mods,before):m.show_viewport=b
 return v,t
rows=[]
for f in (0,36,72,108,144):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 for o in sc.objects:
  if o.type!='MESH' or o.hide_render:continue
  if o.name not in ('Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Core_sword_shield_Shield','Varangian_Helmet_Mail','Varangian_Helmet_Coif','CC0_Head_Only') and 'cloak |' not in o.name:continue
  v,t=points(o,False);local=[chest.inverted()@p for p in v]
  rows.append(dict(frame=f,name=o.name,vertices=len(v),triangles=len(t),world_bounds=[[min(p[a] for p in v) for a in range(3)],[max(p[a] for p in v) for a in range(3)]],chest_bounds=[[min(p[a] for p in local) for a in range(3)],[max(p[a] for p in local) for a in range(3)]],modifiers=[(m.type,m.show_viewport,m.show_render) for m in o.modifiers]))
record('baseline_geometry.json',dict(source_sha256=SOURCE_SHA,rows=rows))
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(600,8);sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Overnight ladder preview only'].hide_render=True
for view,facing in [('front',3),('left',1),('rear',7),('left_quarter',0)]:
 turn.rotation_euler.z=math.radians((3-facing)*45)
 focus=Vector((0,0,1.18));angle=math.radians(10);sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.8
 for f in (0,72):
  sc.frame_set(f);bpy.context.view_layer.update();out=OUT/'baseline_views'/view;out.mkdir(parents=True,exist_ok=True);comp.shot(out/f'{f:03}.png')
print('BASELINE_DIAGNOSED',flush=True)
