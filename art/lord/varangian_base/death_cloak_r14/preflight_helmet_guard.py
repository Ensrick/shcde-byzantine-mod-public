"""Refuse a closed helmet guard that traps existing fixed cloth supports."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from helmet_guard import add_helmet_guard
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
proxy=add_helmet_guard(cl.collision_settings.collection);helmet=bpy.data.objects['Lord_Helmet_Cylinder.001']
s=json.loads((folder.parent/'front_socket_preflight_v2.json').read_text());ids=list(range(1491,1491+33))+s['front_pins'];required=.002+.002+.001
minimum=1e9;bad=[];max_source_outside=-1e9
for k in range(649):
 f=120+k/2;i=int(f);a=f-i;bpy.context.scene.frame_set(i,subframe=a);bpy.context.view_layer.update()
 v,t=gk.world_mesh(proxy);tri=v[t];centers=tri.mean(1);n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 n[np.sum(n*(centers-v.mean(0)),axis=1)<0]*=-1
 hv,_=gk.world_mesh(helmet);outside=np.max(np.einsum('tij,ij->ti',hv[:,None,:]-centers[None,:,:],n))
 max_source_outside=max(max_source_outside,float(outside));tree=gk.world_bvh(proxy)
 A=cloth.data.shape_keys.key_blocks[f'Neckline target {i:03d}'];B=cloth.data.shape_keys.key_blocks[f'Neckline target {min(i+1,444):03d}']
 for index in ids:
  p=np.array(A.data[index].co)*(1-a)+np.array(B.data[index].co)*a;d=float(tree.find_nearest(p)[3]);signed=np.sum(n*(p-centers),axis=1)
  minimum=min(minimum,d)
  if np.max(signed)<=0 or d<required:bad.append(dict(frame=f,index=index,inside=bool(np.max(signed)<=0),distance=d))
 if k%100==0:print('## Closed helmet guard preflight',f,'bad',len(bad),flush=True)
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=len(ids),minimum_distance=minimum,required_gap=required,unsafe=bad,
 maximum_original_helmet_outside_m=max_source_outside,proxy_vertices=len(proxy.data.vertices),proxy_faces=len(proxy.data.polygons),bone_parent=proxy.parent_bone,
 pass_guard=not bad and max_source_outside<1e-5,
 scope='Closed outward-normal rigid Head-parented guard contains original helmet at649 sample times and keeps all39 actual animated target supports outside with5mm margin. No source geometry/pose change; not full cloth simulation or naturalness acceptance.')
(folder/'helmet_guard_preflight.json').write_text(json.dumps(result,indent=2));print('## Closed helmet guard result',result['pass_guard'],minimum,flush=True);assert result['pass_guard'],bad[:3]
