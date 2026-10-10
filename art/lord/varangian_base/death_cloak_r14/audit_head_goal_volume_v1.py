"""Actual head skin containment of every nominal neckline goal over the action.

No convex envelope, proxy insertion, original mesh or rig mutation. Winding
inside witnesses are interpreted only after welded physical closure is checked.
"""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0})
for ob in bpy.context.scene.objects:
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=False
head=bpy.data.objects['CC0_Head_Only'];bad=[];minimum=1e9;closed=None;topology=None
for step in range(649):
 frame=120+step/2;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
 q,_=gk.world_mesh(cloth);v,t=gk.world_mesh(head)
 if step==0:
  mesh=bpy.data.meshes.new('R14 temporary head topology audit');mesh.from_pydata(v.tolist(),[],t.tolist());bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
  closed=all(len(e.link_faces)==2 for e in bm.edges)
  topology=dict(welded_closed=closed,boundary_edges=sum(len(e.link_faces)==1 for e in bm.edges),nonmanifold_edges=sum(len(e.link_faces)>2 for e in bm.edges),signed_volume_m3=bm.calc_volume(signed=True))
  bm.free();bpy.data.meshes.remove(mesh)
 used=v[np.unique(t)];bounds=np.array([used.min(0),used.max(0)])
 tree=gk.world_bvh(head)
 for index in pins:
  p=q[index];distance=float(tree.find_nearest(Vector(p))[3]);minimum=min(minimum,distance)
  if not np.all(p>=bounds[0]) or not np.all(p<=bounds[1]):continue
  a,b,c=(v[t]-p).transpose(1,0,2);la,lb,lc=[np.linalg.norm(x,axis=1) for x in (a,b,c)]
  det=np.einsum('ij,ij->i',a,np.cross(b,c));den=la*lb*lc+np.einsum('ij,ij->i',a,b)*lc+np.einsum('ij,ij->i',b,c)*la+np.einsum('ij,ij->i',c,a)*lb
  winding=float((2*np.arctan2(det,den)).sum()/(4*np.pi))
  if abs(winding)>.5:bad.append(dict(frame=frame,index=index,winding=winding,distance_m=distance))
 if step%100==0:print('## Actual head goal volume',step,'witnesses',len(bad),flush=True)
record=dict(samples=649,pins=len(pins),topology=topology,minimum_head_distance_m=minimum,inside_witnesses=bad,
 closed_and_no_inside_witnesses=bool(closed and not bad),
 scope='Actual unchanged head triangles, welded closure and nominal goal solid-angle inside witnesses over649 times. No convex proxy, no physics correction, no scene save. Input trajectories only, not actual elastic cloth movement.')
(folder/'head_goal_volume_audit.json').write_text(json.dumps(record,indent=2));print('## Actual head goal volume complete',closed,len(bad),minimum,flush=True)
