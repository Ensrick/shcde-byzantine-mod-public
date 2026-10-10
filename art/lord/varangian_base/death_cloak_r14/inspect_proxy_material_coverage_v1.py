"""Closed component signs and coverage of actual rendered helmet surface points."""
import bpy,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
proxy=bpy.data.objects['R14 thin helmet guard'];v,t=gk.world_mesh(proxy)
source_v,source_t=gk.world_mesh(bpy.data.objects['Lord_Helmet_Cylinder.001']);samples=np.concatenate([source_v,source_v[source_t].mean(1)])
neighbors=[set() for _ in v]
for face in t:
 for a in face:neighbors[int(a)].update(int(b) for b in face)
remaining=set(range(len(v)));components=[]
while remaining:
 first=next(iter(remaining));ids={first};front=[first];remaining.remove(first)
 while front:
  for j in neighbors[front.pop()]:
   if j in remaining:remaining.remove(j);ids.add(j);front.append(j)
 components.append(ids)
records=[];all_windings=[];positive=[]
for i,ids in enumerate(components):
 faces=np.array([face for face in t if int(face[0]) in ids]);p=v[faces]
 volume=float(np.einsum('ij,ij->i',p[:,0],np.cross(p[:,1],p[:,2])).sum()/6)
 wind=[]
 for start in range(0,len(samples),32):
  a,b,c=(p[None,:,:,:]-samples[start:start+32,None,None,:]).transpose(2,0,1,3)
  la,lb,lc=[np.linalg.norm(x,axis=2) for x in (a,b,c)]
  det=np.einsum('ijk,ijk->ij',a,np.cross(b,c));den=la*lb*lc+np.einsum('ijk,ijk->ij',a,b)*lc+np.einsum('ijk,ijk->ij',b,c)*la+np.einsum('ijk,ijk->ij',c,a)*lb
  wind.extend((2*np.arctan2(det,den)).sum(1)/(4*np.pi))
 wind=np.array(wind);all_windings.append(wind)
 records.append(dict(component=i,vertices=len(ids),faces=len(faces),world_signed_volume_m3=volume,
                     rendered_surface_samples=len(samples),inside_samples=int((abs(wind)>.5).sum()),winding_min=float(wind.min()),winding_max=float(wind.max())))
 if volume>0:positive.append(i)
total=np.sum(all_windings,axis=0)
record=dict(components=records,positive_components=positive,combined_rendered_surface_inside_samples=int((abs(total)>.5).sum()),source_surface_samples=len(samples),
 scope='At120 only: exact closed-component signed volumes and solid-angle coverage of every original rendered vertex plus triangle centroid. Not full continuous surface containment, native correction or cloth acceptance.')
(folder/'proxy_material_coverage.json').write_text(json.dumps(record,indent=2));print('## Proxy material coverage',json.dumps(record),flush=True)
