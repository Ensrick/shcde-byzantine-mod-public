"""Mounted-rest cloth fit in the actual skinning frame; no bone/weight edits."""
import bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
NAME='Cataphract_Varangian_Torso_R1'
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def regions(ob):
 raw=np.array([list(v.co) for v in ob.data.vertices]);adj=[set() for v in raw]
 for e in ob.data.edges:
  a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 seen=set();parts=[]
 for i in range(len(raw)):
  if i in seen:continue
  stack=[i];seen.add(i);p=[]
  while stack:
   a=stack.pop();p.append(a)
   for b in adj[a]-seen:seen.add(b);stack.append(b)
  parts.append(p)
 parts.sort(key=len,reverse=True)
 assert [len(p) for p in parts[:4]]==[484,415,314,250]
 # Source topology calibrated by R11 color-ID front and both-side proof.
 return raw,adj,parts
def skin_matrices(ob,rig):
 assert len(ob.modifiers)==1 and ob.modifiers[0].type=='ARMATURE'
 assert not ob.modifiers[0].use_deform_preserve_volume
 groups={g.index:g.name for g in ob.vertex_groups};bones={n:np.array(b.matrix@rig.data.bones[n].matrix_local.inverted()) for n,b in rig.pose.bones.items()}
 out=[];world=np.array(rig.matrix_world);tow=np.array(rig.matrix_world.inverted()@ob.matrix_world)
 for v in ob.data.vertices:
  ws=[(bones[groups[g.group]],g.weight) for g in v.groups if groups[g.group] in bones and g.weight>0]
  sk=sum((a*w for a,w in ws),np.zeros((4,4)))/sum(w for _,w in ws) if ws else np.eye(4)
  out.append(world@sk@tow)
 return np.array(out)
def build(gk,reduction=.15,clearance=.014):
 ob=bpy.data.objects[NAME];rig=ob.modifiers[0].object;raw,adj,parts=regions(ob);co,tr=gk.world_mesh(ob)
 mats=skin_matrices(ob,rig);pred=np.einsum('nij,nj->ni',mats,np.c_[raw,np.ones(len(raw))])[:,:3]
 calibration=float(np.linalg.norm(pred-co,axis=1).max());assert calibration<2e-6,calibration
 original=ob.data;original.use_fake_user=True;ob.data=original.copy();ob.data.name='Cataphract_R11_Local_Riding_Skirt_Fit'
 x=raw.copy();pants=set(parts[2]+parts[3]);garment=set(parts[0]+parts[1]+parts[9]);allowed={i for i in garment if raw[i,2]<.955}
 # Keep knee interfaces and trouser waistband fixed. Only upper-thigh bulk.
 for part,side in [(2,'l'),(3,'r')]:
  ids=parts[part];p=raw[ids];bone=rig.data.bones['thigh_'+side];h=np.array(bone.head_local);axis=np.array(bone.tail_local)-h;axis/=np.linalg.norm(axis)
  cent=h+((p-h)@axis)[:,None]*axis;influence=smooth(.59,.74,p[:,2])*(1-smooth(.91,.995,p[:,2]))
  x[ids]=p-(p-cent)*(reduction*influence[:,None])
 for v,p in zip(ob.data.vertices,x):v.co=p
 ob.data.update();bpy.context.view_layer.update();co,tr=gk.world_mesh(ob)
 pt=[list(t) for t in tr if all(int(i) in pants for i in t)];st=[list(t) for t in tr if all(int(i) in garment for i in t)]
 tree=BVHTree.FromPolygons(co.tolist(),pt,all_triangles=True)
 # The donor has a separate brown inner skirt. Keep it underneath the red
 # padded outer skirt, rather than projecting both layers onto one envelope.
 lining=set(parts[9]);target_clearance={i:(.004 if i in lining else clearance) for i in allowed}
 delta=np.zeros_like(co)
 # Raise the hem a little at the thighs; center split and belt stay put.
 for i in allowed:
  hem=smooth(.955,.72,raw[i,2]);side=smooth(.055,.16,abs(raw[i,0]));delta[i,2]=.020*hem*side
 # Fit evaluated cloth outside the actual pants, smoothing only the edit delta.
 for iteration in range(12):
  proposal=delta.copy()
  for i in allowed:
   pos=Vector(co[i]+delta[i]);loc,n,face,d=tree.find_nearest(pos)
   if loc is None:continue
   signed=(pos-loc).dot(n);fade=1-smooth(.92,.955,raw[i,2]);gap=target_clearance[i]
   if signed<gap and d<.10:
    proposal[i]+=np.array(n)*(gap-signed)*fade
  for _ in range(2):
   prior=proposal.copy()
   for i in allowed:
    near=list(adj[i]);proposal[i]=.70*prior[i]+.30*np.mean(prior[near],axis=0) if near else prior[i]
  delta=proposal
 # One final projection prevents smoothing reintroducing penetration.
 for i in allowed:
  pos=Vector(co[i]+delta[i]);loc,n,face,d=tree.find_nearest(pos)
  if loc is not None and d<.10:
   signed=(pos-loc).dot(n);fade=1-smooth(.92,.955,raw[i,2]);gap=target_clearance[i]
   if signed<gap:delta[i]+=np.array(n)*(gap-signed)*fade
  wanted=co[i]+delta[i];x[i]=(np.linalg.inv(mats[i])@np.r_[wanted,1])[:3]
 for v,p in zip(ob.data.vertices,x):v.co=p
 ob.data.update();bpy.context.view_layer.update()
 newco,_=gk.world_mesh(ob);a=BVHTree.FromPolygons(newco.tolist(),pt,all_triangles=True);b=BVHTree.FromPolygons(newco.tolist(),st,all_triangles=True);pairs=a.overlap(b)
 report={'source_skinning_calibration_m':calibration,'pants_reduction_max':reduction,'skirt_clearance_m':clearance,'changed_vertices':np.where(np.linalg.norm(x-raw,axis=1)>1e-7)[0].tolist(),
  'raw_max_delta_m':float(np.linalg.norm(x-raw,axis=1).max()),'skirt_world_max_delta_m':float(np.linalg.norm(delta,axis=1).max()),'remaining_contacts':len(pairs),
  'remaining_skirt_triangle_raw_z':[[float(raw[st[j],2].min()),float(raw[st[j],2].max())] for i,j in pairs],
  'skirt_selection':sorted(allowed),'pants_selection':sorted(pants),'protected_vertices':sorted(set(range(len(raw)))-allowed-pants)}
 return report,raw,newco,pt,st
