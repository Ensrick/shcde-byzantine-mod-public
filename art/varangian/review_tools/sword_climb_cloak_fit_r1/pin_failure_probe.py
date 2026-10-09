"""Localize fixed-pin failures against actual displayed contact triangles."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
p=OUT/'Native_Cloth_Setup_R1.blend';bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
setup=json.loads((OUT/'climb_setup.json').read_text());rows=[]
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear();return v,t
for entry in setup['source_cloth']:
 o=bpy.data.objects[entry['name']]
 for m in o.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
  if m.type=='SOLIDIFY':m.show_viewport=True
 bpy.context.view_layer.update();v,t=surf(o);tree=BVHTree.FromPolygons(v,t,all_triangles=True);N=len(o.data.vertices);pins=set(entry['pins'])
 for name in ('Varangian_Armour_Torso','Varangian_Core_sword_shield_Shield'):
  bv,bt=surf(bpy.data.objects[name]);pairs=tree.overlap(BVHTree.FromPolygons(bv,bt,all_triangles=True));ids=sorted({i%N for j,k in pairs if all(i%N in pins for i in t[j]) for i in t[j]})
  rows.append(dict(garment=o.name,body=name,indices=ids,points_chest={i:list(chest.inverted()@v[i]) for i in ids},clasp_distance={i:(v[i]-bpy.data.objects['Chest clasp disk'].matrix_world.translation).length for i in ids}))
record('pin_failure_probe.json',dict(setup_sha256=sha(p),rows=rows));print('PIN_FAILURE_PROBE',rows,flush=True)
