import bpy,sys,math,importlib.util
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'));from geometry import surface
bpy.ops.wm.open_mainfile(filepath=str(O/'body_shield.blend'),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects[TURN].rotation_euler.z=0;bpy.context.view_layer.update();v,t,w=surface(AXE);tree=BVHTree.FromPolygons(v,t,all_triangles=True);contacts={}
for n in ['Male_Peasant_Arms','Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Helmet_Steel']:
 a,b,c=surface(n);pairs=tree.overlap(BVHTree.FromPolygons(a,b,all_triangles=True));contacts[n]={'pairs':len(pairs),'location':list(sum((a[b[j][0]] for i,j in pairs),Vector())/len(pairs)) if pairs else None}
write('entry_contacts.json',contacts);print('ENTRY_CONTACTS',contacts,flush=True)
spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,4);sc.cycles.device='CPU';sc.render.resolution_x=400;sc.render.resolution_y=480;folder=O/'entry_proof';folder.mkdir(exist_ok=False)
for name,yaw,elev in [('front',0,10),('quarter',45,12),('side',90,10)]:
 bpy.data.objects[TURN].rotation_euler.z=math.radians(yaw);focus=Vector((0,-.05,.95));a=math.radians(elev);sc.camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.5;bpy.context.view_layer.update();comp.shot(folder/(name+'.png'))
