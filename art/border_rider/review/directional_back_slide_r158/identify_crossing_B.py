import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/shoulder_sling_r146'),str(R/'art/border_rider/review/back_slide_r157'),str(R/'art/border_rider/review/soft_sling_shot_r156')]
import inspect_fitting as read,geometry_reader as geo,body_frame,torso_hull
row=json.loads((O/'build_standing_aim_3_B.json').read_bytes());bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']))
ref=np.load(R/'art/border_rider/review/shoulder_sling_r146/_work/body_reference.npz')['points']
results=[]
for phase in (724.,731.,741.,751.,773.):
 read.frame(phase);shaft,st=geo.world(bpy.data.objects['R158_Carried_Lance']);points,tri=geo.world(bpy.data.objects['BR_R89_Display_Warrior_Part_Upper']);hits=BVHTree.FromPolygons(shaft,st,all_triangles=True).overlap(BVHTree.FromPolygons(points,tri,all_triangles=True));ids=np.unique(tri[[i[1] for i in hits]].ravel()) if hits else np.array([],int);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);torso_hull.hull(bpy.data.objects,geo.world,rot,off)
 results.append({'frame':phase,'pairs':len(hits),'crossing_world_min':points[ids].min(0).tolist() if len(ids) else None,'crossing_world_max':points[ids].max(0).tolist() if len(ids) else None,'actual_torso_vertex_fraction':float(torso_hull._selection[ids].mean()) if len(ids) else None,'crossing_torso_local_center':((points[ids].mean(0)-off)@rot).tolist() if len(ids) else None})
(O/'crossing_identification_B.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
print('## R158 CROSSING IDENTIFICATION',json.dumps(results),flush=True)
