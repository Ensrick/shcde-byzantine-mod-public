"""Measure actual lance/hand crossings before considering a correction."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(H.parent/'design_r70')]
import bulk_surface,grip_contacts
assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects[S['lance']];glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];rows=[]
for f in [1,14,14.5,15,15.25,15.5,15.75,16,16.5,17,18,19,20]:
 s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();a,at=bulk_surface.surface(o);b,bt=bulk_surface.surface(glove);at=np.array(at);bt=np.array(bt)
 pairs=BVHTree.FromPolygons(a.tolist(),at.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(b.tolist(),bt.tolist(),all_triangles=True));points=grip_contacts.points(a,at,b,bt,pairs)
 grip=np.array(o.matrix_world@Vector((0,0,S['station'])));palm=np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@Vector(S['palm_local']))
 row={'frame':f,'crossing_points':len(points),'grip':grip.tolist(),'palm':palm.tolist(),'grip_to_palm_m':float(np.linalg.norm(grip-palm))}
 if len(points):row.update(max_grip_distance_m=float(np.linalg.norm(points-grip,axis=1).max()),max_palm_distance_m=float(np.linalg.norm(points-palm,axis=1).max()),points=points.tolist())
 rows.append(row)
 print('## measured release',f,{k:v for k,v in row.items() if k not in ['points','grip','palm']},flush=True)
names=[o.name for o in s.objects if 'Scabbard' in o.name or 'scabbard' in o.name]
(H/'release_diagnostic.json').write_text(json.dumps({'scene_sha256':S['sha256'],'measurements':rows,'scabbard_parts':names},indent=2),encoding='utf-8')
