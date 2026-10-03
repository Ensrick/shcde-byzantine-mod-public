"""Broad poll cap with explicit ear apertures and forward-open eye blinders."""
import bpy,math,sys,importlib.util,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
module=importlib.util.spec_from_file_location('r8_fitting_reference',R/'art/cataphract/candidates/head_coverage_r8/armor.py')
r8=importlib.util.module_from_spec(module);module.loader.exec_module(r8)
FACE='Cataphract_R9_Joined_Poll_Face_Armor'
POLL='Cataphract_R9_Broad_Poll_Ear_Holes'
BLINDERS=['Cataphract_R9_Eye_Blinder_L','Cataphract_R9_Eye_Blinder_R']
OLD_HEAD=r8.HEAD;NECK=r8.NECK
JOIN_Y=.0640625
def smooth(t):
 t=max(0.,min(1.,t));return t*t*(3-2*t)
def angle(y):return 1.55+1.12*smooth((y-.012)/.040)
def aperture(y,a):return ((y+.057)/.047)**2+((abs(a)-.86)/.51)**2

def face_guard(f):
 src=bpy.data.objects[OLD_HEAD];ob=src.copy();ob.data=src.data.copy();ob.name=FACE
 bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_viewport=False
 group=ob.vertex_groups.new(name='R9_Keep_Lower_Face')
 for v in ob.data.vertices:
  p=f.inv@v.co
  if p.y>=JOIN_Y-3e-6:group.add([v.index],1.,'REPLACE')
 m=ob.modifiers.new('R9_Poll_Join','MASK');m.vertex_group=group.name;m.threshold=.5;m.use_smooth=False
 ob.modifiers.move(len(ob.modifiers)-1,0)
 ob['equipment_region']='Preserved R8 lower face guard; upper poll replaced by fitted broad cap'
 return ob

def poll(f):
 # The Head-weighted skull has a 77mm maximum Z in the named Head frame.
 # Exclude ear geometry above that surface; explicit holes expose the ears.
 faces=[]
 for tri in f.horse.data.loop_triangles:
  if not set(tri.vertices).issubset(f.head_ids):continue
  points=[f.inv@f.coords[i] for i in tri.vertices]
  if any(p.z>.080 and p.y<.025 and abs(p.x)>.030 for p in points):continue
  faces.append(tuple(tri.vertices))
 skull_triangles=len(faces)
 f.triangles['poll']=faces;f.trees['poll']=BVHTree.FromPolygons(f.coords,faces,all_triangles=True)
 import gear_kit as gk
 pose=f.rig.matrix_world@f.rig.pose.bones['Head'].matrix
 pose_inv=pose.inverted();neck_tree=gk.world_bvh(bpy.data.objects[NECK]);neck_lifts=0
 rows,cols=41,73;verts=[];ws=[];uv=[];fields=[];misses=[]
 for row,y in enumerate(np.linspace(-.125,JOIN_Y,rows)):
  for col,a in enumerate(np.linspace(-angle(y),angle(y),cols)):
   centre=f.head@Vector((0,float(y),0));n=f.axis@Vector((math.sin(a),0,math.cos(a)))
   field=aperture(y,a)
   hit=f.trees['poll'].ray_cast(centre+n*1.5,-n)
   if hit[0] is None:
    assert field<.70,('Skull fit missed outside ear opening',float(y),float(a),field)
    p=centre+n*.080;misses.append((row,col,field))
   else:p=hit[0]+n*(.018+.015*smooth((JOIN_Y-y)/.10))
   # Let the wider cap sit outside the existing neck armor, never cut through it.
   local=f.inv@p;outward=Vector((math.sin(a),0,math.cos(a)))
   world_origin=pose@Vector((0,float(y),0));world_n=(pose.to_3x3()@outward).normalized()
   neck_hit=neck_tree.ray_cast(world_origin+world_n*1.5,-world_n)
   if neck_hit[0] is not None:
    neck_local=pose_inv@neck_hit[0]
    wanted=neck_local.dot(outward)+.022
    if wanted>local.dot(outward):p+=n*(wanted-local.dot(outward));neck_lifts+=1
   # The neck shell ends in a thin side rim. Radial rays can miss that rim;
   # provide a continuous raised side skirt instead of local spike corrections.
   p+=n*(.020*smooth((abs(a)-1.2)/.35)*smooth((JOIN_Y-y)/.02))
   weights={'Head':1.}
   if row==rows-1:
    src=bpy.data.objects[OLD_HEAD];sv=src.data.vertices[15*73+col];p=sv.co.copy()
    weights={src.vertex_groups[g.group].name:g.weight for g in sv.groups if src.vertex_groups[g.group].name in f.rig.data.bones}
   verts.append(p);ws.append(weights);uv.append((col/(cols-1),row/(rows-1)));fields.append(field)
 faces=[(row*cols+col,row*cols+col+1,(row+1)*cols+col+1,(row+1)*cols+col) for row in range(rows-1) for col in range(cols-1)]
 ob=f.mesh(POLL,verts,faces,ws,uv,r8.OLD_HEAD)
 keep=ob.vertex_groups.new(name='R9_Ear_Apertures')
 for i,field in enumerate(fields):
  w=max(0.,min(1.,.5+(field-1.)*.5))
  if w>0:keep.add([i],w,'REPLACE')
 mask=ob.modifiers.new('Two_Smooth_Ear_Holes','MASK');mask.vertex_group=keep.name;mask.threshold=.5;mask.use_smooth=True
 ob.modifiers.move(len(ob.modifiers)-1,0)
 ob['equipment_region']='Broad skull cap around both ear roots; fixed Head-space apertures'
 ob['ear_hole_centres']='Head-local Y -0.057m; polar angle +/-0.86 radians'
 ob['ear_hole_radii']='Axial 0.047m; angular 0.51 radians'
 return ob,{'skull_triangles':skull_triangles,'hole_only_missed_samples':misses,'base_vertices':len(verts),
  'neck_clearance_lift_samples':neck_lifts,'ear_aperture_vertices':sum(x<1 for x in fields),'between_ears_vertices':sum(aperture(-.057,0)>1 and abs((f.inv@p).x)<.035 and (f.inv@p).y<.015 for p in verts)}

def join_head(face,cap):
 # Evaluate only the aperture masks, leaving positions and original bone weights
 # in bind space. Use the identical 73-vertex seam as a shared mesh boundary.
 verts=[];faces=[];uvs=[];weights=[];lookup={};seam_reuse=0
 for ob in [face,cap]:
  saved=[(m,m.show_viewport) for m in ob.modifiers]
  for m in ob.modifiers:
   if m.type!='MASK':m.show_viewport=False
  bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
  mapping={}
  for v in me.vertices:
   key=tuple(round(float(x),6) for x in v.co)
   if key in lookup:idx=lookup[key];seam_reuse+=1
   else:
    idx=len(verts);lookup[key]=idx;verts.append(v.co.copy())
    weights.append({ob.vertex_groups[g.group].name:g.weight for g in v.groups if ob.vertex_groups[g.group].name in bpy.data.objects['AnimalArmature'].data.bones})
   mapping[v.index]=idx
  for p in me.polygons:
   faces.append(tuple(mapping[i] for i in p.vertices));uvs.append([list(me.uv_layers.active.data[li].uv) for li in p.loop_indices])
  ev.to_mesh_clear()
  for m,shown in saved:m.show_viewport=shown
 assert seam_reuse==73,('Expected complete joined seam',seam_reuse)
 me=bpy.data.meshes.new(FACE+'_JoinedMesh');me.from_pydata([list(v) for v in verts],[],faces);me.update()
 ob=bpy.data.objects.new(FACE+'_Combined',me);bpy.context.scene.collection.objects.link(ob);ob.parent=face.parent;ob.matrix_parent_inverse=face.matrix_parent_inverse.copy()
 for i,ws in enumerate(weights):
  assert sum(ws.values())>.99,(i,ws)
  for n,w in ws.items():g=ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n);g.add([i],w,'REPLACE')
 layer=me.uv_layers.new(name='Fitted_armor_lamellae')
 for p,values in zip(me.polygons,uvs):
  p.use_smooth=True
  for li,value in zip(p.loop_indices,values):layer.data[li].uv=value
 me.materials.append(face.material_slots[0].material)
 arm=ob.modifiers.new('Original_Horse_Head_Weights','ARMATURE');arm.object=face.parent;arm.use_deform_preserve_volume=True
 sub=ob.modifiers.new('Dense_skin_fit','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=1;sub.render_levels=1
 thick=ob.modifiers.new('Steel_shell_thickness','SOLIDIFY');thick.thickness=.005;thick.offset=0
 bpy.data.objects.remove(face,do_unlink=True);bpy.data.objects.remove(cap,do_unlink=True);ob.name=FACE
 ob['equipment_region']='Continuous poll and face armor with two fitted ear holes and original eye openings'
 ob['joined_seam_vertices']=seam_reuse
 return ob

def blinders(f):
 out=[]
 for sign,name in zip((-1,1),BLINDERS):
  eye='Kenchoo_Sphere' if sign<0 else 'Kenchoo_Sphere.001'
  ob=bpy.data.objects[eye]
  centre=f.inv@(f.rig.matrix_world.inverted()@ob.matrix_world@sum((v.co for v in ob.data.vertices),Vector())/len(ob.data.vertices))
  assert sign*centre.x>.05,(name,list(centre))
  rows,cols=19,41;verts=[];uv=[]
  for row,phi in enumerate(np.linspace(-math.radians(70),math.radians(70),rows)):
   for col,theta in enumerate(np.linspace(-math.radians(55),math.radians(20),cols)):
    # Keep the upper/lower edges outside the face rather than collapsing a dome into it.
    x=sign*(abs(centre.x)+.011+.036*math.cos(phi)*math.cos(theta))
    y=centre.y+.038*math.cos(phi)*math.sin(theta)
    z=centre.z+.038*math.sin(phi)
    side_centre=f.head@Vector((0,y,z));side_n=f.axis@Vector((sign,0,0))
    skin=f.trees['head'].ray_cast(side_centre+side_n*1.5,-side_n)
    if skin[0] is not None:x=sign*max(abs(x),abs((f.inv@skin[0]).x)+.012)
    verts.append(f.head@Vector((x,y,z)))
    uv.append((theta*.038/.32331185947,phi*.038/.28482496431))
  faces=[(row*cols+col,row*cols+col+1,(row+1)*cols+col+1,(row+1)*cols+col) for row in range(rows-1) for col in range(cols-1)]
  if sign<0:faces=[tuple(reversed(p)) for p in faces]
  me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata([list(p) for p in verts],[],faces);me.update()
  obj=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(obj);obj.parent=f.rig;obj.matrix_parent_inverse=Matrix.Identity(4)
  for p in me.polygons:p.use_smooth=True
  vg=obj.vertex_groups.new(name='Head');vg.add(list(range(len(verts))),1.,'REPLACE')
  arm=obj.modifiers.new('Rigid_Horse_Head_Binding','ARMATURE');arm.object=f.rig
  layer=me.uv_layers.new(name='Fitted_armor_lamellae')
  for face in me.polygons:
   for li in face.loop_indices:layer.data[li].uv=uv[me.loops[li].vertex_index]
  me.materials.append(bpy.data.objects[OLD_HEAD].material_slots[0].material)
  thick=obj.modifiers.new('Blinder_Steel_Thickness','SOLIDIFY');thick.thickness=.0035;thick.offset=0
  obj['equipment_region']='Lateral eye blinder with forward opening'
  obj['eye_socket_head_local']=list(centre);out.append(obj)
 return out
