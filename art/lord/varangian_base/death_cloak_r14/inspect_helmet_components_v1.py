"""Read-only connected-component/overlap audit of the actual helmet proxy."""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();records=[]
for name in ['Lord_Helmet_Cylinder.001','R14 thin helmet guard']:
 v,t=gk.world_mesh(bpy.data.objects[name]);mesh=bpy.data.meshes.new('R14 component probe');mesh.from_pydata(v.tolist(),[],t.tolist());bm=bmesh.new();bm.from_mesh(mesh)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6);bm.verts.ensure_lookup_table();bm.verts.index_update()
 remaining=set(bm.verts);components=[]
 while remaining:
  start=next(iter(remaining));connected={start};front=[start];remaining.remove(start)
  while front:
   for edge in front.pop().link_edges:
    for other in edge.verts:
     if other in remaining:remaining.remove(other);connected.add(other);front.append(other)
  components.append(connected)
 trees=[];counts=[]
 for component in components:
  faces={f for vert in component for f in vert.link_faces};ids=sorted({x.index for f in faces for x in f.verts});lookup={j:i for i,j in enumerate(ids)}
  points=[tuple(bm.verts[j].co) for j in ids];polys=[[lookup[x.index] for x in f.verts] for f in faces]
  trees.append(BVHTree.FromPolygons(points,polys));counts.append(dict(vertices=len(ids),faces=len(faces)))
 overlaps=[dict(a=i,b=j,pairs=len(trees[i].overlap(trees[j]))) for i in range(len(trees)) for j in range(i+1,len(trees))]
 records.append(dict(object=name,components=counts,cross_component_surface_pairs=overlaps));bm.free();bpy.data.meshes.remove(mesh)
(folder/'helmet_components.json').write_text(json.dumps(dict(records=records,scope='Welded actual world triangle components and cross-component surface overlaps at120. No scene save, union fix or full cloth claim.'),indent=2));print('## Helmet components',json.dumps(records),flush=True)
