import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_fit_r6'
sys.path[:0]=[str(HERE),str(R/'art/tools')];import model,gear_kit as gk
rows=[]
for an,bn in [(model.BLANKET,model.FRONT),(model.BLANKET,model.HIND),(model.BLANKET,'Cataphract_Varangian_Torso_R1'),
 ('Cataphract_R6_Curved_Saddle_Seat','Kenchoo_Body_CC0_Gaits_PROOF'),
 ('Cataphract_R6_Curved_Saddle_Seat','Cataphract_Varangian_Torso_R1')]:
 a,t=gk.world_mesh(bpy.data.objects[an]);b,u=gk.world_mesh(bpy.data.objects[bn]);ta=BVHTree.FromPolygons(a.tolist(),t.tolist(),all_triangles=True)
 tb=BVHTree.FromPolygons(b.tolist(),u.tolist(),all_triangles=True);pairs=ta.overlap(tb);ids=sorted({i for i,j in pairs})
 q=a[np.unique(t[ids])] if ids else np.zeros((0,3));centres=a[t[ids]].mean(1) if ids else q
 distances=[float(tb.find_nearest(p)[3]) for p in centres]
 rows.append({'a':an,'b':bn,'pairs':len(pairs),'contact_vertices_bounds':[q.min(0).tolist(),q.max(0).tolist()] if ids else None,
 'contact_face_centroid_nearest_distance_m':[min(distances),max(distances)] if distances else None})
record=json.loads((OUT/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/record['contract']['source']))
old=bpy.data.objects['BR_Tack'];q,t=gk.world_mesh(old);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
baseline={n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']}
(OUT/'contact_diagnostics.json').write_text(json.dumps({'new_contact_regions':rows,'inherited_old_tack_contacts':baseline},indent=2));print('## saddle contact regions',json.dumps(rows),baseline,flush=True)
