"""Joint whole-kit clearance against body and neighboring cases, not one obstacle."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/review/shield_collision_r71')]
import bulk_surface
from contact_geometry import crossing_pairs
S=json.loads((H/'scene_receipt_glove_contact_rejected.json').read_text());assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
parts=[bpy.data.objects[n] for n in S['floor_fit']['objects'][:4]]
targets=[bpy.data.objects[n] for n in ['Cataphract_Varangian_Gloved_Hands_R2','Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_BR_Riding_Quiver','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Mameluke_Fitted_Tapered_Sash_R4','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']]
directions=[np.array([x,y,0.])/np.hypot(x,y) for x,y in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]]
trials=[d*length for length in [.015,.02,.025,.03,.04,.05,.06] for d in directions];rows=[]
for f in [43,47,49,51,53,55,59,61,63,65,67,69,73,193]:
 s.frame_set(f);bpy.context.view_layer.update();meshes={o.name:bulk_surface.surface(o) for o in parts};body={}
 for o in targets:
  v,t=bulk_surface.surface(o);t=np.array(t);ids=np.unique(t);body[o.name]=(v,t,v[ids].min(0),v[ids].max(0),BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True))
 results=[]
 for delta in [np.zeros(3)]+trials:
  hits={}
  for name,(a,at) in meshes.items():
   at=np.array(at);q=a+delta;ids=np.unique(at);lo,hi=q[ids].min(0),q[ids].max(0);tree=None
   for n,(v,t,blo,bhi,bvh) in body.items():
    if np.any(hi<blo) or np.any(bhi<lo):continue
    if tree is None:tree=BVHTree.FromPolygons(q.tolist(),at.tolist(),all_triangles=True)
    count=crossing_pairs(q,at,v,t,tree.overlap(bvh))
    if count:hits[name+' vs '+n]=count
  results.append({'offset':delta.tolist(),'length_m':float(np.linalg.norm(delta)),'hits':hits})
 rows.append({'frame':f,'trials':results})
 print('## joint kit clearance',f,'best',next((r for r in results if not r['hits']),None),flush=True)
(H/'joint_kit_clearance_diagnostic.json').write_text(json.dumps({'source_sha256':S['sha256'],'parts':[o.name for o in parts],'targets':[o.name for o in targets],'rows':rows},indent=2),encoding='utf-8')
