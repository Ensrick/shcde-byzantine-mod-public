"""Read-only initial fitted garment contacts; sewn failures must be fixed early."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=OUT/'Native_Cloth_Setup_R1.blend';bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
garments=[o for o in sc.objects if o.name.startswith('Fitted climbing cloak | ')]
for o in garments:
 for m in o.modifiers:
  if m.type=='CLOTH':m.show_viewport=False;m.show_render=False
  if m.type=='SOLIDIFY':m.show_viewport=True;m.show_render=True
bpy.context.view_layer.update();setup=json.loads((OUT/'climb_setup.json').read_text());rows=[]
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@x.co for x in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True),t,len(v)
names=('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Shield')
body={n:surface(bpy.data.objects[n]) for n in names}
for o in garments:
 tree,t,count=surface(o);pins=set(next(x['pins'] for x in setup['source_cloth'] if x['name']==o.name));N=len(o.data.vertices)
 for name,(other,_,_) in body.items():
  pairs=tree.overlap(other);pinned=sum(all(i%N in pins for i in t[j]) for j,_ in pairs)
  rows.append(dict(garment=o.name,body=name,triangle_pairs=len(pairs),fully_pinned_pairs=pinned))
record('initial_contact_checks.json',dict(setup_sha256=sha(p),rows=rows,limits='Initial fitted input only, not native moving output. Exact rendered thickness, all triangles.'))
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(600,8);review_device(sc);sc.render.use_motion_blur=False;bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Overnight ladder preview only'].hide_render=True
for view,angle in [('front',0),('rear_cloak_diagnostic',180),('left',90)]:
 bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians(angle)
 if view=='rear_cloak_diagnostic':
  for o in sc.objects:
   if 'Shield' in o.name:o.hide_render=True
 focus=Vector((0,0,1.18));sc.camera.location=focus+Vector((0,-6,1));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.8
 folder=OUT/'initial_diagnostic';folder.mkdir(exist_ok=True);comp.shot(folder/f'{view}.png')
print('INITIAL_CONTACTS',rows,flush=True)
