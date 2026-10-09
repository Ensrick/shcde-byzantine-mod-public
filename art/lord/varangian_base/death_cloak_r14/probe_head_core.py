"""Signed collar containment against the wearer's actual head convex core."""
import bpy,bmesh,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');g=cloth.vertex_groups[cl.settings.vertex_group_mass]
ids=[v.index for v in cloth.data.vertices for x in v.groups if x.group==g.index and x.weight>0]
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
head=bpy.data.objects['CC0_Head_Only'];rows=[]
for f in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(head);q,_=gk.world_mesh(cloth)
 bm=bmesh.new();[bm.verts.new(p) for p in v];bm.verts.ensure_lookup_table();hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 junk=[x for x in hull.get('geom_interior',[])+hull.get('geom_unused',[]) if isinstance(x,bmesh.types.BMVert)]
 if junk:bmesh.ops.delete(bm,geom=list(set(junk)),context='VERTS')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0
 normals=np.array([tuple(p.normal) for p in bm.faces]);points=np.array([tuple(p.verts[0].co) for p in bm.faces]);offset=(normals*points).sum(1)
 signed=(q[ids]@normals.T-offset).max(1);inside=[dict(index=i,maximum_outward_plane_distance_m=float(s)) for i,s in zip(ids,signed) if s<0]
 rows.append(dict(frame=f,head_vertices=len(v),core_faces=len(bm.faces),inside_pins=inside,head_bounds=[v.min(0).tolist(),v.max(0).tolist()]))
 bm.free()
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),pins=len(ids),observations=rows,
 scope='Read-only9-pose signed halfspace containment of actual target points in actual CC0 head convex core. No simulation or original model edits. Convex skin envelope can fill small facial concavities; not full continuous body containment.')
(folder/'head_core_probe.json').write_text(json.dumps(result,indent=2));print('## Head core inside targets',[(r['frame'],len(r['inside_pins'])) for r in rows],flush=True)
