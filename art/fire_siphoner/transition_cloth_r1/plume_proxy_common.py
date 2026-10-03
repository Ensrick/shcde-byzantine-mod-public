"""Native low-resolution cloth proxy driving the untouched detailed hair mesh."""
import bpy,json
import numpy as np
from mathutils import Matrix
import plume_common as strand
PLUME=strand.PLUME;COLLIDERS=strand.COLLIDERS;_maps={};last_proxy_native=None
evaluated=strand.evaluated;clear=strand.clear

def basis(du,dv):
 x=du/np.linalg.norm(du,axis=-1,keepdims=True);y=dv-x*np.sum(dv*x,axis=-1,keepdims=True);y/=np.linalg.norm(y,axis=-1,keepdims=True);z=np.cross(x,y)
 return np.stack((x,y,z),axis=-1)

def interpolate(grid,rows,columns):
 a=np.floor(rows).astype(int).clip(0,9);b=np.floor(columns).astype(int).clip(0,3);u=rows-a;v=columns-b
 p00=grid[a,b];p01=grid[a,b+1];p10=grid[a+1,b];p11=grid[a+1,b+1]
 pos=p00*((1-u)*(1-v))[:,None]+p01*((1-u)*v)[:,None]+p10*(u*(1-v))[:,None]+p11*(u*v)[:,None]
 du=(p01-p00)*(1-u)[:,None]+(p11-p10)*u[:,None];dv=(p10-p00)*(1-v)[:,None]+(p11-p01)*v[:,None]
 return pos,basis(du,dv)

def setup(scene):
 original,sim,cloth,pins,settings,added,ground,collection=strand.setup(scene)
 co=np.array([v.co[:] for v in original.data.vertices])*70;components=json.loads((strand.HERE/'inspection.json').read_text())['plume']['components'];assert len(components)==36
 rings=np.stack([co[sorted(c['ids'])].reshape(21,3,3).mean(1) for c in components]);center=rings.mean(0);widths=np.array([max(abs(co[[sorted(c['ids'])[r*3+k] for c in components for k in range(3)],0]-center[r,0]))+.002 for r in range(21)])
 grid=np.array([[center[r]+np.array((w*widths[r],0,0)) for w in np.linspace(-1,1,5)] for r in range(0,21,2)])
 faces=[(r*5+c,r*5+c+1,(r+1)*5+c+1,(r+1)*5+c) for r in range(10) for c in range(4)];me=bpy.data.meshes.new('FS_Plume_Cloth_Proxy_R1');me.from_pydata(grid.reshape(-1,3).tolist(),[],faces);me.update();sim.data=me
 sim.vertex_groups.clear();group=sim.vertex_groups.new(name='FS_Plume_Proxy_Root_R1');exclusion=sim.vertex_groups.new(name='FS_Plume_Proxy_Root_Exclusion_R1')
 for r in range(11):
  weight=1. if r<=1 else .9 if r==2 else .85 if r==3 else .8
  group.add(list(range(r*5,r*5+5)),weight,'REPLACE')
 exclusion.add(list(range(15)),1.,'REPLACE');cloth.settings.vertex_group_mass=group.name;cloth.collision_settings.vertex_group_object_collisions=exclusion.name
 s=cloth.settings;s.quality=20;s.mass=.003;s.pin_stiffness=30;s.air_damping=10;s.bending_stiffness=2;s.tension_stiffness=35;s.compression_stiffness=35;s.shear_stiffness=20;s.bending_damping=12;s.tension_damping=12;s.compression_damping=12;s.shear_damping=12
 rows=np.empty(len(co));columns=np.empty(len(co))
 for c in components:
  for index,i in enumerate(sorted(c['ids'])):
   r=index//3;rows[i]=r/2.;columns[i]=2.+2.*(co[i,0]-center[r,0])/widths[r]
 assert columns.min()>=0 and columns.max()<=4
 pos,frames=interpolate(grid,rows,columns);offsets=np.einsum('nji,nj->ni',frames,co-pos);_maps[sim.name]=(rows,columns,offsets,co)
 settings.update(method='Native Cloth on an 11x5 quad ribbon proxy. Detailed strands follow bilinear position and orthonormal local patch frames; their rest offsets preserve the original detailed geometry.',proxy_vertices=55,proxy_faces=40,proxy_full_pin_rows=[0,1],proxy_taper_weights={2:.9,3:.85},proxy_tail_goal=.8,quality=s.quality,mass=s.mass,air_damping=s.air_damping,pin_stiffness=s.pin_stiffness,bending_stiffness=s.bending_stiffness,tension_stiffness=s.tension_stiffness,compression_stiffness=s.compression_stiffness,shear_stiffness=s.shear_stiffness)
 pins['method']='Actual detailed front roots remain at original fitting; native proxy first two rows fixed to helmet, next two tapered, remainder supported goal 0.8.'
 return original,sim,cloth,pins,settings,added,ground,collection

def simulate(scene,sim,cloth,original,total):
 global last_proxy_native
 cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=total;cloth.point_cache.use_disk_cache=False
 with bpy.context.temp_override(object=sim,active_object=sim,point_cache=cloth.point_cache):bpy.ops.ptcache.free_bake()
 rows,columns,offsets,base=_maps[sim.name];states=[];world=[];proxy_states=[]
 for f in range(1,total+1):
  scene.frame_set(f);bpy.context.view_layer.update();proxy=evaluated(sim);assert len(proxy)==55 and np.isfinite(proxy).all();pos,frames=interpolate(proxy.reshape(11,5,3),rows,columns);co=pos+np.einsum('nij,nj->ni',frames,offsets)
  proxy_states.append(proxy.copy());transform=original.matrix_world.inverted()@sim.matrix_world;arr=co@np.array(transform.to_3x3()).T+np.array(transform.translation);states.append(arr);world.append(co@np.array(sim.matrix_world.to_3x3()).T+np.array(sim.matrix_world.translation))
  if f==1:assert np.max(np.linalg.norm(arr*70-base,axis=1))<1e-6,'Proxy rest mapping must reproduce original mesh exactly'
  if f%90==0:print('NATIVE PROXY PLUME',f,'/',total,flush=True)
 del _maps[sim.name]
 last_proxy_native=np.array(proxy_states)
 return np.array(states),np.array(world)
