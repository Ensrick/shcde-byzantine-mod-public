"""Native dirt grains follow the real blade, then release under gravity to ground."""
import math,random
import bpy
from mathutils import Matrix,Vector
from motion_path import source_time,cubic,DURATION
def add_dirt(scene,tool_pose,N,FPS):
 rng=random.Random(47);mat=bpy.data.materials.new('R47_Dark_Loam');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.145,.081,.035,1);p.inputs['Roughness'].default_value=.94;p.inputs['Metallic'].default_value=0
 grains=[];report=[];old=bpy.data.objects['B3_Soil_Lump'];old.hide_render=True
 for j in range(14):
  x=(j%4-1.5)*.031+rng.uniform(-.006,.006);z=.91+(j//4)*.034+rng.uniform(-.005,.005);local=Vector((x,.023+rng.uniform(0,.014),z));size=Vector((rng.uniform(.023,.030),rng.uniform(.018,.025),rng.uniform(.026,.037)))
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1);o=bpy.context.object;o.name=f'R47_Dirt_Grain_{j:02}';o.rotation_mode='QUATERNION';o.data.materials.append(mat)
  for v in o.data.vertices:v.co*=rng.uniform(.87,1.12)
  o['role']='dirt_load_and_side_dump';o['separate_from_character']=True;release=1.87+(j%4)*.017;T=tool_pose(release)[0];origin=T@local;h=1/600;velocity=(tool_pose(release+h)[0]@local-tool_pose(release-h)[0]@local)/(2*h)
  velocity+=Vector((rng.uniform(-.05,.07),rng.uniform(-.07,.07),rng.uniform(.015,.095)));orientation=T.to_quaternion();omega=Vector((rng.uniform(-3,3),rng.uniform(-3,3),rng.uniform(-3,3)))
  # Conservative bounding sphere keeps every tumbling vertex above ground.
  radius=max((Vector((v.co.x*size.x,v.co.y*size.y,v.co.z*size.z))).length for v in o.data.vertices)
  flight=(velocity.z+math.sqrt(velocity.z**2+19.62*max(0,origin.z-radius)))/9.81;landing=origin+velocity*flight+Vector((0,0,-4.905*flight*flight));landing.z=radius
  state=[]
  for f in range(1,N+1):
   t=(f-1)/FPS;u=source_time(t);loaded=cubic(max(0,min(1,(u-1.48)/.16)));visible=u>=1.48 and t<DURATION-.15
   if t<release:
    A=tool_pose(t)[0];o.location=A@local;o.rotation_quaternion=A.to_quaternion();o.scale=size*max(loaded,.00001);stage='blade'
   else:
    dt=min(t-release,flight);o.location=origin+velocity*dt+Vector((0,0,-4.905*dt*dt));o.location.z=max(radius,o.location.z);o.rotation_quaternion=Matrix.Rotation(omega.length*dt,4,omega.normalized()).to_quaternion()@orientation;o.scale=size;stage='flight' if t-release<flight else 'landed'
   if not visible:o.scale=size*.00001
   if t>=DURATION-.10:
    A=tool_pose(0)[0];o.location=A@local;o.rotation_quaternion=A.to_quaternion();stage='reset_hidden'
   o.hide_render=not visible
   for path in ('location','rotation_quaternion','scale','hide_render'):o.keyframe_insert(path,frame=f)
   state.append({'frame':f,'phase':stage,'visible':visible,'position':list(o.location)})
  for fc in o.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
  report.append({'object':o.name,'local_blade_center':list(local),'release_s':release,'origin':list(origin),'velocity_m_s':list(velocity),'gravity_m_s2':9.81,'flight_s':flight,'landing':list(landing),'conservative_vertex_radius_m':radius,'states':state})
 return {'grains':report,'load_source_time':1.48,'release_range_s':[1.87,1.921],'scope':'Native visible dirt load on correctly oriented cup; small separating crumb velocities atop measured blade velocity, gravity9.81, conservative floor stop. Loop resets dirt near endpoint; not a persistence/world terrain system.'}
