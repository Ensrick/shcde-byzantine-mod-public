"""Three-phase actual-contact diagnostic; never substitutes for full native gates."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
cloth=[o for o in bpy.context.scene.objects if o.name.startswith('Fitted climbing cloak | ')]
names=['Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension','Varangian_Core_sword_shield_Shield']
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True)
rows=[]
for f in (0,72,144):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();a={o.name:surface(o) for o in cloth};b={n:surface(bpy.data.objects[n]) for n in names}
 for garment,tree in a.items():
  for name,body in b.items():
   contacts=tree.overlap(body)
   if contacts:rows.append(dict(frame=f,garment=garment,body=name,triangle_pairs=len(contacts)))
 pairs=a[cloth[0].name].overlap(a[cloth[1].name])
 if pairs:rows.append(dict(frame=f,garment=cloth[0].name,body=cloth[1].name,triangle_pairs=len(pairs)))
record('quick_contacts.json',dict(candidate_sha256=r['candidate_sha256'],sampled_frames=[0,72,144],issues=rows,limits='Three integer phases only; head/floor/self containment and full native action still need complete gates.'))
print(rows,flush=True)
