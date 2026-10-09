"""Find the smallest horizontal whole-kit offset that clears the actual mitten."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(H.parent/'design_r70'),str(R/'art/cataphract/review/shield_collision_r71')]
import bulk_surface,grip_contacts
from contact_geometry import crossing_pairs
S=json.loads((H/'scene_receipt.json').read_text());assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;o=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
directions=[np.array([x,y,0.])/np.hypot(x,y) for x,y in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]]
results=[]
for f in [49,51,53,55,57,59,61,63,65,67,69,73,193]:
 s.frame_set(f);bpy.context.view_layer.update();a,at=bulk_surface.surface(o);b,bt=bulk_surface.surface(glove);at=np.array(at);bt=np.array(bt);tree=BVHTree.FromPolygons(b.tolist(),bt.tolist(),all_triangles=True)
 trials=[]
 for length in [0,.005,.01,.015,.02,.025,.03,.04,.05,.06]:
  for d in directions:
   q=a+d*length;pairs=BVHTree.FromPolygons(q.tolist(),at.tolist(),all_triangles=True).overlap(tree);count=crossing_pairs(q,at,b,bt,pairs)
   trials.append({'offset':(d*length).tolist(),'length_m':length,'crossing_pairs':count})
 pairs=BVHTree.FromPolygons(a.tolist(),at.tolist(),all_triangles=True).overlap(tree);points=grip_contacts.points(a,at,b,bt,pairs)
 row={'frame':f,'original_crossing_points':len(points),'points':points.tolist(),'trials':trials};results.append(row)
 print('## actual hilt/mitten clearance',f,'best clear',next((r for r in trials if not r['crossing_pairs']),None),flush=True)
(H/'kit_clearance_diagnostic.json').write_text(json.dumps({'scene_sha256':S['sha256'],'results':results},indent=2),encoding='utf-8')
