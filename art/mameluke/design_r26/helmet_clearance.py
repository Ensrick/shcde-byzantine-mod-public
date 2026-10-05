"""Audition minimal forward seating after uniform shrink; no checkpoint edit."""
import bpy,json,sys
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['source']);F=Matrix(m['head_frame']);helmet=bpy.data.objects[m['helmet_object']];selected=set(json.loads((H.parent/'design_r13/probe.json').read_text())['selected_vertices']);polys=[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=selected];ids=sorted({i for p in polys for i in p});index={old:i for i,old in enumerate(ids)};polys=[[index[i] for i in p] for p in polys];pivot=F@Vector((0,0,.14));coords=[pivot+(helmet.matrix_world@helmet.data.vertices[i].co-pivot)*.9 for i in ids];head=gk.world_bvh(bpy.data.objects['CC0_Head_Only']);rows=[]
for shift in [0,.002,.004,.006,.008,.010,.012,.015]:
 delta=F.to_3x3()@Vector((0,-shift,0));tree=BVHTree.FromPolygons([p+delta for p in coords],polys);count=len(tree.overlap(head));rows.append({'forward_shift_m':shift,'nasal_head_triangle_pairs':count})
passed=[r for r in rows if r['nasal_head_triangle_pairs']==0];assert passed;chosen=passed[0]['forward_shift_m']+.001
(H/'helmet_clearance.json').write_text(json.dumps({'source_sha256':m['source_sha256'],'auditions':rows,'chosen_shift_with_1mm_margin_m':chosen,'scope':'Recomputed uniform 90% helmet from frozen source, before any seat shift; nasal/head static contact audition only. Rerun final eyes/wrap checks.'},indent=2));print('## helmet clearance',json.dumps(rows),'chosen',chosen,flush=True)
