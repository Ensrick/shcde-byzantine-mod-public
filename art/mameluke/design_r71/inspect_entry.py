"""Locate crossings physically, rather than classify a whole long shaft face."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r67'),str(H.parent/'design_r70')]
from build import frame,sha
import bulk_surface,grip_contacts
rows=[]
for filename in ['rejected_inward_scene_receipt.json','scene_receipt.json']:
 S=json.loads((H/filename).read_text());assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene'])
 arrow=bpy.data.objects[S['arrow']]
 for f in [1,40.5,193]:
  frame(f);av,at=bulk_surface.surface(arrow);at=np.asarray(at,dtype=np.int32);tree=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True)
  for name in ['Kenchoo_Body_CC0_Gaits_PROOF',S['anchor']['object'],'Cataphract_R10_Leather_Reins']:
   bv,bt=bulk_surface.surface(bpy.data.objects[name]);bt=np.asarray(bt,dtype=np.int32);other=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
   points=grip_contacts.points(av,at,bv,bt,tree.overlap(other));m=np.asarray(arrow.matrix_world.inverted())
   local=points@m[:3,:3].T+m[:3,3]
   row={'candidate':filename,'scene_sha256':S['sha256'],'frame':f,'host':name,'crossing_points':len(points),'arrow_world_axis':list(arrow.matrix_world.to_3x3().col[2]),
    'local_z_range_m':[float(local[:,2].min()),float(local[:,2].max())] if len(points) else None,'points_beyond_entry_25mm':int((local[:,2]>.025).sum()) if len(points) else 0}
   rows.append(row);print('## measured entry crossings',row,flush=True)
for row in rows:
 if row['host']=='Cataphract_R10_Leather_Reins':
  assert row['crossing_points']>0 if row['candidate']=='rejected_inward_scene_receipt.json' else row['crossing_points']==0
 else:assert row['crossing_points']>0 and row['points_beyond_entry_25mm']==0
(H/'entry_crossing_diagnostic.json').write_text(json.dumps({'checks':rows,'red_actual_reins_contacts':True,'corrected_actual_reins_clear':True,'host_intersections_localized_behind_entry':True,'scope':'Three actual native phases per candidate, not full action acceptance'},indent=2),encoding='utf-8')
