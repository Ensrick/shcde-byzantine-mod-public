"""Acquire adjacent front-clasp fabric sockets and audit their intended paths.

No source geometry/pose changes or per-frame fitting. Refuse unsafe sockets.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
assert folder.name=='sewn_v1' and hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
scene=bpy.context.scene;scene.frame_set(120);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];solid=next(m for m in old.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
v,t=gk.world_mesh(old);center=gk.world_mesh(bpy.data.objects['Chest clasp disk'])[0].mean(0)
distance=np.linalg.norm(v[:1491]-center,axis=1);eligible=np.flatnonzero((distance>.032)&(distance<.085))
supports=[];pins=[]
for side in [-1,1]:
 target=center+np.array([side*.05,0,0]);ids=eligible[np.argsort(np.linalg.norm(v[eligible]-target,axis=1))[:8]]
 pins.extend(ids.tolist());supports.append(dict(side=side,target=target.tolist(),indices=ids.tolist()))
pins=sorted(set(pins));assert len(pins)==16
T0=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy();local={i:T0.inverted()@Vector(v[i]) for i in pins}
protected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=old]
minimum=1e9;worst=None;near=[]
for f in range(120,445,2):
 scene.frame_set(f);bpy.context.view_layer.update();T=rig.matrix_world@rig.pose.bones['spine_03'].matrix;points={i:T@p for i,p in local.items()}
 for ob in protected:
  q,_=gk.world_mesh(ob)
  if not len(q):continue
  tree=gk.world_bvh(ob)
  for i,p in points.items():
   hit=tree.find_nearest(p)
   if hit[0] is None:continue
   d=float(hit[3])
   if d<minimum:minimum=d;worst=dict(frame=f,index=i,object=ob.name)
   if d<.005:near.append(dict(frame=f,index=i,object=ob.name,distance=d))
out=Path(sys.argv[-1]);assert not out.exists()
result=dict(source_sha256=r['candidate_sha256'],front_pins=pins,supports=supports,source_clasp_center=center.tolist(),source_positions={str(i):v[i].tolist() for i in pins},
 samples=163,minimum_surface_distance_m=minimum,worst=worst,unsafe=near,pass_socket_margin=not near,
 scope='Adjacent existing-clasp supports:16 original fabric vertices, unmodified chest-driven trajectories at163 integer samples,5mm nearest-surface margin. Not full shell/interior/continuous collision or cloth naturalness approval.')
out.write_text(json.dumps(result,indent=2));print('## Front clasp socket margin',minimum,'unsafe',len(near),flush=True)
assert not near,near[:3]
