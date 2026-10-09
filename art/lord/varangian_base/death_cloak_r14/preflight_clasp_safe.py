"""Select only real-clasp adjacent fabric sockets with full sampled5mm margin.

The first16 candidate sockets and all rejected contacts remain in the receipt.
Only the chosen fixed indices may become pins; no positions are changed.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
first=Path(sys.argv[-1]);previous=json.loads(first.read_text());out=first.with_name('front_socket_preflight_v2.json');assert not out.exists()
assert folder.name=='sewn_v1' and hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']==previous['source_sha256']
scene=bpy.context.scene;scene.frame_set(120);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];solid=next(m for m in old.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
v,t=gk.world_mesh(old);pins=previous['front_pins'];assert len(pins)==16
for i in pins:assert np.linalg.norm(v[i]-previous['source_positions'][str(i)])<1e-7
T0=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy();local={i:T0.inverted()@Vector(v[i]) for i in pins}
protected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=old]
minimum={i:1e9 for i in pins};worst={};near=[]
for k in range(649):
 f=120+k/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();T=rig.matrix_world@rig.pose.bones['spine_03'].matrix;points={i:T@p for i,p in local.items()}
 for ob in protected:
  q,_=gk.world_mesh(ob)
  if not len(q):continue
  tree=gk.world_bvh(ob)
  for i,p in points.items():
   hit=tree.find_nearest(p)
   if hit[0] is None:continue
   d=float(hit[3])
   if d<minimum[i]:minimum[i]=d;worst[i]=dict(frame=f,object=ob.name)
   if d<.005:near.append(dict(frame=f,index=i,object=ob.name,distance=d))
 if k%100==0:print('## Real clasp preflight',f,flush=True)
safe=sorted(i for i in pins if minimum[i]>=.005);supports=[dict(s,indices=[i for i in s['indices'] if i in safe]) for s in previous['supports']]
passed=all(len(s['indices'])>=3 for s in supports)
result=dict(source_sha256=r['candidate_sha256'],first_probe_sha256=hashlib.sha256(first.read_bytes()).hexdigest(),candidate_pins=pins,front_pins=safe,supports=supports,
 source_positions={str(i):v[i].tolist() for i in safe},samples=649,minimum_surface_distance_m=min(minimum[i] for i in safe) if safe else None,
 per_candidate_minimum={str(i):dict(distance=minimum[i],**worst[i]) for i in pins},rejected_contacts=near,unsafe=[],pass_socket_margin=passed,
 scope='Selected fixed original cloth sockets adjacent to the actual chest clasp, at least3 per side,649 half-native samples, unchanged5mm nearest-surface margin. Rejected candidate paths retained. No position edits or per-frame fitting; not a full shell/interior/continuous collision or cloth naturalness certificate.')
out.write_text(json.dumps(result,indent=2));print('## Safe real-clasp sockets',safe,'pass',passed,flush=True);assert passed,supports
