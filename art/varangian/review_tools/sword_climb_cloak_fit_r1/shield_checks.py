"""Actual all-frame back-shield surfaces after the20mm cloth clearance change."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False);sc=bpy.context.scene
names=['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Overnight ladder preview only'];rows=[]
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t;return dict(v=v,t=t,lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();a=surface(bpy.data.objects['Varangian_Core_sword_shield_Shield']);a['tree']=BVHTree.FromPolygons(a['v'],a['t'],all_triangles=True)
 for n in names:
  b=surface(bpy.data.objects[n])
  if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):continue
  pairs=a['tree'].overlap(BVHTree.FromPolygons(b['v'],b['t'],all_triangles=True))
  if pairs:rows.append(dict(frame=f,body=n,triangle_pairs=len(pairs)))
 if f%30==0:print('BACK_SHIELD_CHECK',f,flush=True)
record('shield_checks.json',dict(candidate_sha256=r['candidate_sha256'],frames=[0,144],body_surfaces=names,issues=rows,passed=not rows,limits='Every native integer sample, actual displayed surfaces. Clothing intersections independently measured by cloth_checks; no containment or between-key guarantee.'))
print('BACK_SHIELD_CONTACTS',len(rows),flush=True)
