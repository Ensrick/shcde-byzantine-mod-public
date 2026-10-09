"""Minimal actual-target edge/face constraint reproduction at a failed phase."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;frame=int(sys.argv[-1]);ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in ob.modifiers if m.type=='CLOTH');group=ob.vertex_groups[cl.settings.vertex_group_mass]
pins={v.index for v in ob.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
for o in bpy.context.scene.objects:
 for m in o.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();q,_=gk.world_mesh(ob)
body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o!=ob and o.name!='Lord_R11_Continuous_Cloak']
assert all('Cloth' not in o.name and 'Cloak' not in o.name and 'cloak' not in o.name for o in body)
if 'R14 thin helmet guard' in bpy.data.objects:body.append(bpy.data.objects['R14 thin helmet guard'])
edges=[tuple(e.vertices) for e in ob.data.edges if set(e.vertices)<=pins]
faces=[list(p.vertices) for p in ob.data.polygons if set(p.vertices)<=pins]
face_tree=BVHTree.FromPolygons(q.tolist(),faces,all_triangles=False) if faces else None
hits=[];face_hits=[]
for o in body:
 if not len(o.data.vertices):continue
 tree=gk.world_bvh(o)
 if face_tree:
  pairs=face_tree.overlap(tree)
  if pairs:face_hits.append(dict(object=o.name,pairs=len(pairs),pinned_polygons=[faces[i] for i in sorted({a for a,b in pairs})]))
 for a,b in edges:
  start=Vector(q[a]);delta=Vector(q[b])-start;length=delta.length
  if length>1e-10:
   hit=tree.ray_cast(start,delta.normalized(),length)
   if hit[0] is not None:hits.append(dict(object=o.name,edge=[a,b],point=list(hit[0]),distance=float(hit[3]),edge_length=length))
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),frame=frame,pins=len(pins),pinned_edges=len(edges),fully_pinned_polygons=len(faces),edge_crossings=hits,fully_pinned_face_crossings=face_hits,
 scope='Actual saved target mesh with native Cloth disabled at a captured failed phase. Only fixed-endpoint source edges and wholly pinned polygons versus unchanged body/equipment plus helmet guard. A crossing is a constraint incompatibility; no crossings do not certify cloth dynamics or margin clearance.')
(folder/f'pinned_geometry_{frame:03d}.json').write_text(json.dumps(result,indent=2));print('## Pinned geometry',frame,'edges',len(edges),'faces',len(faces),'crossings',len(hits),sum(x['pairs'] for x in face_hits),flush=True)
