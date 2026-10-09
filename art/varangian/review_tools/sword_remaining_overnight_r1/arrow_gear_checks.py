"""Actual full-frame arrow triangles against the released sword and passive shield."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils.bvhtree import BVHTree
assert ACTION=='arrow'
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
def mesh(n):
 e=bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t
 return v,t
issues=[]
for f in range(2,r['frames'][1]+1):
 bpy.context.scene.frame_set(f)
 for arrow in ('Overnight arrow shaft','Overnight arrow fletching'):
  a=mesh(arrow)
  for gear in ('Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield'):
   b=mesh(gear)
   if any(max(p[i] for p in a[0])<min(p[i] for p in b[0]) or max(p[i] for p in b[0])<min(p[i] for p in a[0]) for i in range(3)):continue
   hit=BVHTree.FromPolygons(*a,all_triangles=True).overlap(BVHTree.FromPolygons(*b,all_triangles=True))
   if hit:issues.append(dict(frame=f,arrow=arrow,gear=gear,triangle_pairs=len(hit)))
record('arrow_gear_checks.json',dict(candidate_sha256=r['candidate_sha256'],frames=[2,r['frames'][1]],issues=issues,clear=not issues,limits='Actual shaft/fletching triangles vs sword/shield at all visible integer frames. Shaft/feather join and intended body/cloak puncture are not tested here; body/floor contacts have separate coverage.'))
print('ARROW_GEAR_CONTACTS',len(issues),flush=True)
