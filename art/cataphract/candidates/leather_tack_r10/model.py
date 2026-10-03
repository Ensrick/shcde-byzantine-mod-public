"""Private leather finish, fitted Head bridle and dependent armor hem bindings."""
import bpy,bmesh,sys,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(R/'art/cataphract/candidates/head_coverage_r8'),str(R/'art/tools')]
import armor,gear_kit as gk
OLD_BLINDERS=['Cataphract_R9_Eye_Blinder_L','Cataphract_R9_Eye_Blinder_R']
HEAD='Cataphract_R9_Joined_Poll_Face_Armor';NECK=armor.NECK
FRONT='Cataphract_R6_Front_Quarter_Armor';HIND='Cataphract_R7_Hind_Quarter_Armor'
OLD_REINS='Cataphract_Reins'
RED=(.31855,.010023,.010023);BLUE=(.010023,.060,.31855)
BRIDLE='Cataphract_R10_Team_Leather_Bridle';REINS='Cataphract_R10_Leather_Reins'

def material(name,crop,team=False):
 source=bpy.data.materials['varangian_armour_torso_gold_trim']
 mat=source.copy();mat.name=name;mat['team_colour']=team;mat['source_leather_crop_top_left']=list(crop)
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 uv=nt.nodes.new('ShaderNodeTexCoord');fraction=nt.nodes.new('ShaderNodeVectorMath');fraction.operation='FRACTION'
 scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY'
 offset=nt.nodes.new('ShaderNodeVectorMath');offset.operation='ADD'
 x0,y0,x1,y1=crop;scale.inputs[1].default_value=((x1-x0)/1024,(y1-y0)/1024,1)
 offset.inputs[1].default_value=(x0/1024,1-y1/1024,0)
 nt.links.new(uv.outputs['UV'],fraction.inputs[0]);nt.links.new(fraction.outputs[0],scale.inputs[0]);nt.links.new(scale.outputs[0],offset.inputs[0])
 for node in nt.nodes:
  if node.type=='TEX_IMAGE':nt.links.new(offset.outputs[0],node.inputs['Vector'])
 for link in list(bs.inputs['Metallic'].links):nt.links.remove(link)
 bs.inputs['Metallic'].default_value=0
 if team:
  albedo=bs.inputs['Base Color'].links[0].from_socket
  luminance=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(albedo,luminance.inputs[0])
  shade=nt.nodes.new('ShaderNodeMapRange');shade.inputs['From Min'].default_value=.025;shade.inputs['From Max'].default_value=.19
  shade.inputs['To Min'].default_value=.52;shade.inputs['To Max'].default_value=.88;nt.links.new(luminance.outputs[0],shade.inputs['Value'])
  tint=nt.nodes.new('ShaderNodeRGB');tint.name='R10_Team_Tint';tint.outputs[0].default_value=(*RED,1)
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
  nt.links.new(tint.outputs[0],mix.inputs[1]);nt.links.new(shade.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
  mat['team_colour_tint_node']=tint.name;mat['equipment_region']='horse_head_bridle_only'
 mat['source_material']=source.name
 return mat

def mesh(name,verts,faces,uvs,mat,parent,weights=None,thickness=.002):
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata([list(v) for v in verts],[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4)
 me.materials.append(mat);uv=me.uv_layers.new(name='Leather_Physical_UV')
 for p in me.polygons:
  p.use_smooth=True
  for li in p.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
 if weights:
  for i,ws in enumerate(weights):
   for n,w in ws.items():g=ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n);g.add([i],float(w),'REPLACE')
  arm=ob.modifiers.new('Native_Horse_Head_Binding','ARMATURE');arm.object=parent
 if thickness:
  shell=ob.modifiers.new('Leather_Thickness','SOLIDIFY');shell.thickness=thickness;shell.offset=0
 return ob

def bind_surface(ob,target):
 # The strip is built on the actively evaluated target in the saved pose.
 # A native saved binding, not a frame callback, follows its subsequent surface.
 mod=ob.modifiers.new('Follow_'+target.name,'SURFACE_DEFORM');mod.target=target;mod.falloff=4
 ob.modifiers.move(len(ob.modifiers)-1,0)
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.object.surfacedeform_bind(modifier=mod.name)
 assert mod.is_bound,(ob.name,'Native surface binding failed')
 return mod

class HeadFit:
 def __init__(self):
  self.f=armor.Fitter();self.rig=self.f.rig;self.pose=self.rig.matrix_world@self.rig.pose.bones['Head'].matrix;self.inv=self.pose.inverted()
  co,tr=gk.world_mesh(self.f.horse);assert len(co)==len(self.f.horse.data.vertices)
  head_tr=[tuple(t) for t in tr if set(map(int,t)).issubset(self.f.head_ids)]
  assert len(head_tr)>1000
  self.skin=BVHTree.FromPolygons(co,head_tr,all_triangles=True);self.guard=gk.world_bvh(bpy.data.objects[HEAD]);self.neck=gk.world_bvh(bpy.data.objects[NECK]);self.rays=0
 def point(self,y,a,clear=.011):
  origin=self.pose@Vector((0,y,0));n=(self.pose.to_3x3()@Vector((math.sin(a),0,math.cos(a)))).normalized()
  # A strap spans openings and layered rims. Fit a nearby outer envelope,
  # rather than diving onto skin whenever a single ray passes through a hole.
  radii=[]
  for dy in [-.012,0,.012]:
   for da in [-.12,0,.12]:
    centre=self.pose@Vector((0,y+dy,0));outward=(self.pose.to_3x3()@Vector((math.sin(a+da),0,math.cos(a+da)))).normalized()
    for tree in [self.skin,self.guard,self.neck]:
     hit=tree.ray_cast(centre+outward*1.5,-outward)
     if hit[0] is not None:radii.append((hit[0]-centre).dot(outward))
  assert radii,('Required bridle fit missed',y,a);self.rays+=1
  p=origin+n*(max(radii)+clear)
  return self.f.head@(self.inv@p)
 def world(self,p):return self.pose@(self.f.inv@p)

def bridle(h,mat):
 verts=[];faces=[];uvs=[];roles={}
 def band(label,samples,width,across):
  start=len(verts);distance=0;previous=None
  for y,a in samples:
   centre=h.point(y,a)
   if previous is not None:distance+=(centre-previous).length
   previous=centre
   for t in np.linspace(-.5,.5,9):
    p=h.point(y+width*t if across=='Y' else y,a if across=='Y' else a+width*t)
    verts.append(p);uvs.append((distance/.13,float(t)+.501))
  for i in range(len(samples)-1):
   for j in range(8):
    k=start+i*9+j;faces.append((k,k+9,k+10,k+1))
  roles[label]={'vertices':len(samples)*9,'width_parameter':width,'direction':across}
 band('poll_crown_behind_ears',[(-.111,float(a)) for a in np.linspace(-1.92,1.92,97)],.018,'Y')
 band('brow_front_of_ears',[(.033,float(a)) for a in np.linspace(-1.87,1.87,97)],.016,'Y')
 band('nose_band',[(.307,float(a)) for a in np.linspace(-math.pi,math.pi,145)],.018,'Y')
 for sign in [-1,1]:
  band('cheek_'+str(sign),[(float(y),sign*(1.85-.13*((y+.11)/.417))) for y in np.linspace(-.111,.307,109)],.13,'A')
 ob=mesh(BRIDLE,verts,faces,uvs,mat,h.rig,[{'Head':1.}]*len(verts),.003)
 offset=0
 for label,region in roles.items():
  g=ob.vertex_groups.new(name='R10_'+label);g.add(list(range(offset,offset+region['vertices'])),1.,'REPLACE');offset+=region['vertices']
 ob['equipment_region']='Team leather crown, brow, nose and cheek bridle';return ob,roles

def reins(h,mat):
 verts=[];faces=[];uvs=[];mounts=[]
 for side in [-1,1]:
  head_sign=-side
  start=h.world(h.point(.307,head_sign*1.72,clear=.011))
  rig_inv=h.rig.matrix_world.inverted();start=rig_inv@start
  saddle=gk.world_bvh(bpy.data.objects['Cataphract_R6_Curved_Pommel']).find_nearest(h.rig.matrix_world@Vector((side*.12,-.543,1.471)))
  assert saddle[0] is not None
  end=rig_inv@(saddle[0]+saddle[1]*.002)
  anchors=[start,Vector((side*.22,start.y+.12,start.z-.06)),Vector((side*.36,-.93,1.20)),Vector((side*.37,-.72,1.13)),Vector((side*.34,-.63,1.24)),end]
  anchors=[anchors[0],*anchors,anchors[-1]];points=[]
  for i in range(1,len(anchors)-2):
   p0,p1,p2,p3=anchors[i-1:i+3]
   for t in np.linspace(0,1,28,endpoint=False):
    points.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
  points.append(anchors[-1]);offset=len(verts);distance=0
  for i,p in enumerate(points):
   tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)];tangent.normalize()
   cross=tangent.cross(Vector((side,0,0))).normalized()
   if i:distance+=(p-points[i-1]).length
   for s in [-1,1]:verts.append(p+cross*s*.0065);uvs.append((distance/.13,.5+s*.49))
  for i in range(len(points)-1):k=offset+i*2;faces.append((k,k+2,k+3,k+1))
  mounts.append({'side':side,'start_rig_local':list(start),'saddle_end_rig_local':list(points[-1])})
 ob=mesh(REINS,verts,faces,uvs,mat,h.rig,thickness=.003)
 bind_surface(ob,h.f.horse);ob['equipment_region']='Pair of slack reins from cheek/nose junctions to saddle sides; no hand grip'
 return ob,mounts

def hem(name,mat):
 source=bpy.data.objects[name];solid=[(m,m.show_viewport) for m in source.modifiers if m.type=='SOLIDIFY']
 for m,state in solid:m.show_viewport=False
 bpy.context.view_layer.update();co,tr=gk.world_mesh(source);counts={};centres={};normals={}
 for tri in tr:
  xyz=co[tri];centre=xyz.mean(0);normal=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]);normal/=max(np.linalg.norm(normal),1e-15)
  for a,b in zip(tri,np.roll(tri,-1)):
   k=tuple(sorted((int(a),int(b))));counts[k]=counts.get(k,0)+1;centres.setdefault(k,[]).append(centre);normals.setdefault(k,[]).append(normal)
 edges=[]
 for (a,b),n in counts.items():
  delta=co[b]-co[a]
  if n==1 and max(co[a,2],co[b,2])<.70 and abs(delta[2])<.55*np.linalg.norm(delta):edges.append((a,b))
 assert len(edges)>50,(name,'Empty lower hem',len(edges))
 adj={};inward={};outer={}
 for a,b in edges:
  adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
  key=tuple(sorted((a,b)));centre=np.mean(centres[key],axis=0);normal=np.mean(normals[key],axis=0)
  for i in [a,b]:inward.setdefault(i,[]).append(centre-co[i]);outer.setdefault(i,[]).append(normal)
 assert max(map(len,adj.values()))<=2
 paths=[];unused=set(adj)
 while unused:
  first=next((i for i in unused if len(adj[i])==1),next(iter(unused)));path=[first];unused.remove(first);prev=None;current=first
  while True:
   choices=adj[current]-({prev} if prev is not None else set())
   nxt=next((v for v in choices if v in unused),None)
   if nxt is None:break
   path.append(nxt);unused.remove(nxt);prev,current=current,nxt
  closed=first in adj[current] and len(path)>2;paths.append((path,closed))
 surface=BVHTree.FromPolygons(co,tr,all_triangles=True);world_inv=source.parent.matrix_world.inverted();verts=[];faces=[];uvs=[]
 for path,closed in paths:
  offset=len(verts);distance=0
  for j,i in enumerate(path):
   n=Vector(np.mean(outer[i],axis=0)).normalized();d=Vector(np.mean(inward[i],axis=0));d-=n*d.dot(n);d.normalize();p=Vector(co[i])
   if j:distance+=(p-Vector(co[path[j-1]])).length
   for along in [-.003,.011,.024]:
    point=p+d*along
    if along>0:
     hit=surface.find_nearest(point);assert hit[0] is not None;point=hit[0]+hit[1]*.009
    else:point+=n*.009
    verts.append(world_inv@point);uvs.append((distance/.19,(along+.003)/.027*.998))
  for j in range(len(path) if closed else len(path)-1):
   next_j=(j+1)%len(path)
   for k in range(2):a=offset+j*3+k;b=offset+next_j*3+k;faces.append((a,b,b+1,a+1))
 for m,state in solid:m.show_viewport=state
 bpy.context.view_layer.update()
 ob=mesh('Cataphract_R10_'+('Front' if name==FRONT else 'Hind')+'_Leather_Hem',verts,faces,uvs,mat,source.parent,thickness=.002)
 bind_surface(ob,source);ob['equipment_region']='Sewn brown leather binding along actual lower skirt boundary'
 group=ob.vertex_groups.new(name='R10_Lower_Hem');group.add(list(range(len(verts))),1.,'REPLACE')
 return ob,{'boundary_edges':len(edges),'boundary_vertices':len(adj),'paths':[(len(p),closed) for p,closed in paths],'band_width_m':.027}

def build():
 leather=material('Cataphract_R10_Worn_Brown_Leather',(480,579,605,625))
 lining=material('Cataphract_R10_Rider_Matching_Hem_Leather',(70,350,260,358))
 team=material('Cataphract_R10_Team_Leather_Bridle',(480,579,605,625),True)
 objects=[];hidden=[]
 for name in OLD_BLINDERS:
  source=bpy.data.objects[name];ob=source.copy();ob.data=source.data.copy();ob.name=name.replace('R9','R10');bpy.context.scene.collection.objects.link(ob)
  ob.data.materials[0]=leather;objects.append(ob);source.hide_render=True;source.hide_viewport=True;hidden.append(name)
 h=HeadFit();ob,roles=bridle(h,team);objects.append(ob);ob,mounts=reins(h,leather);objects.append(ob)
 old=bpy.data.objects[OLD_REINS];old.hide_render=True;old.hide_viewport=True;hidden.append(OLD_REINS)
 hems={}
 for name in [FRONT,HIND]:ob,report=hem(name,lining);objects.append(ob);hems[name]=report
 bpy.context.view_layer.update()
 return objects,hidden,{'bridle_regions':roles,'fitting_rays':h.rays,'rein_mounts':mounts,'hem_regions':hems,'team_material':team.name,'brown_material':leather.name,'hem_material':lining.name}
