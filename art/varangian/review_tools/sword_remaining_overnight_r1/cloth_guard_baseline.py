"""Actual approved R7 guard cloth overlaps; contextual evidence, never a waiver."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils.bvhtree import BVHTree
assert ACTION=='climb' and sha(GUARD)==GUARD_SHA
setup=json.loads((OUT/'climb_setup.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(GUARD),load_ui=False)
sc=bpy.context.scene;sc.frame_set(25);bpy.context.view_layer.update()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t;return BVHTree.FromPolygons(v,t,all_triangles=True),t,len(v)
names=['Varangian_Armour_Torso','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Shield'];bodies={n:surface(bpy.data.objects[n]) for n in names};rows=[]
garments={}
for entry in setup['source_cloth']:
 tree,tri,count=surface(bpy.data.objects[entry['name']]);N=len(entry['points']);assert count in (N,2*N);pins=set(entry['pins']);garments[entry['name']]=tree
 for n,(body,_,_) in bodies.items():
  pairs=tree.overlap(body);pinned=sum(all(i%N in pins for i in tri[j]) for j,_ in pairs)
  rows.append(dict(garment=entry['name'],body=n,triangle_pairs=len(pairs),fully_pinned_triangle_pairs=pinned,other_triangle_pairs=len(pairs)-pinned))
layer=list(garments);layer_pairs=garments[layer[0]].overlap(garments[layer[1]])
record('cloth_guard_baseline.json',dict(source=str(GUARD),source_sha256=GUARD_SHA,frame=25,setup_sha256=sha(OUT/'climb_setup.json'),rows=rows,layer_triangle_pairs=len(layer_pairs),limits='Actual original guard rendered-thickness surfaces only. Different posed body and shield mount; this does not establish identical intersection pairs, penetration depths or acceptable climb cloth. No contacts waived.'))
print('GUARD_CLOTH_CONTACTS',rows,flush=True)
