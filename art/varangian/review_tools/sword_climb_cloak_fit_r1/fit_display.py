"""Fresh fitted display from the preserved native setup; raw cloth stays in R10.
This is constrained garment deformation, explicitly not an untouched physics bake.
"""
import bpy,bmesh,sys,json,math,shutil,time,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
prior=OUT.parent/'r10';assert REVISION in ('r11','r12') and not (OUT/'manifest.json').exists()
failure=prior/'failure_bunching_loop_and_proxy';failure.mkdir(exist_ok=True)
for p in (prior/'loop_checks.json',prior/'review_progress.json',prior/'proxy_checks_driver.log',H/'proxy_checks.py',H/'build_cloth.py',H/'review_driver.py'):
 shutil.copy2(p,failure/p.name)
(failure/'reason.json').write_text(json.dumps(dict(observed='Native shoulder bunching,111/129mm endpoint jumps,18.7micrometre rigid proxy envelope deficit. R10 immutable; source action and sheath preserved.',next='R11 constrained fitted display from clean skinned garment input. Full displayed body contact gates retained; no untouched-physics claim.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
action_name=bpy.data.objects['Shared_Humanoid_CC0_Rig'].animation_data.action.name
clean_seed={}
if REVISION=='r12':
 bpy.ops.wm.open_mainfile(filepath=str(GUARD),load_ui=False);bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
 guard_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard_chest=guard_rig.matrix_world@guard_rig.pose.bones['spine_03'].matrix
 for o in bpy.context.scene.objects:
  if o.type=='MESH' and not o.hide_render and ('Shoulder wrap' in o.name or 'Back mantle' in o.name):
   state=[(m,m.show_viewport) for m in o.modifiers if m.type=='SOLIDIFY']
   for m,v in state:m.show_viewport=False
   bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
   label='Shoulder wrap' if 'Shoulder wrap' in o.name else 'Back mantle';clean_seed[label]=[guard_chest.inverted()@e.matrix_world@v.co for v in me.vertices];e.to_mesh_clear()
   for m,v in state:m.show_viewport=v
 assert set(clean_seed)=={'Shoulder wrap','Back mantle'}
bpy.ops.wm.open_mainfile(filepath=str(prior/'Native_Cloth_Setup_R1.blend'),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
with bpy.data.libraries.load(str(SOURCE),link=False) as (data_from,data_to):data_to.actions=[action_name]
rig.animation_data.action=data_to.actions[0]
cloth=[o for o in sc.objects if o.name.startswith('Fitted climbing cloak | ')]
assert len(cloth)==2
for o in sc.objects:
 for m in o.modifiers:
  if m.type in ('CLOTH','COLLISION'):m.show_viewport=False;m.show_render=False
for o in cloth:
 for m in o.modifiers:
  if m.type=='SOLIDIFY':m.show_viewport=False;m.show_render=False
if clean_seed:
 sc.frame_set(0);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;rest={b.name:rig.matrix_world@b.matrix_local for b in rig.data.bones}
 for o in cloth:
  label='Shoulder wrap' if 'Shoulder wrap' in o.name else 'Back mantle';points=[chest@p for p in clean_seed[label]];assert len(points)==len(o.data.vertices)
  groups={g.index:g.name for g in o.vertex_groups}
  for v,p in zip(o.data.vertices,points):
   weights=[(groups[g.group],g.weight) for g in v.groups if groups[g.group] in rest]
   deform=sum(((rig.matrix_world@rig.pose.bones[n].matrix)@rest[n].inverted()*w for n,w in weights),Matrix.Identity(4)*0);v.co=deform.inverted()@p
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();v=[e.matrix_world@p.co for p in me.vertices];e.to_mesh_clear();return v
def hull(points):
 bm=bmesh.new()
 for p in points:bm.verts.new(p)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 bm.normal_update();tree=BVHTree.FromBMesh(bm)
 center=sum((v.co for v in bm.verts),Vector())/len(bm.verts);planes=[]
 for face in bm.faces:
  n=face.normal.copy();p=face.verts[0].co
  if n.dot(p-center)<0:n=-n
  planes.append((*n,-n.dot(p)))
 coordinates=np.array([list(v.co) for v in bm.verts]);bm.free();return tree,np.array(planes),coordinates.min(axis=0),coordinates.max(axis=0)
def correction(tree,planes,lo,hi,p,margin):
 if any(p[i]<lo[i]-margin or p[i]>hi[i]+margin for i in range(3)):return None
 q,n,_,d=tree.find_nearest(p)
 inside=(p-q).dot(n)<0 and float(np.max(planes[:,:3]@np.array(p)+planes[:,3]))<0
 if inside:
  direction=(q-p).normalized() if d>1e-8 else n
  return direction*(d+margin)
 if d<margin:return (p-q).normalized()*(margin-d)
 return None
arms_object=bpy.data.objects['Male_Peasant_Arms'];arm_groups={g.index:g.name for g in arms_object.vertex_groups};arm_segments={}
for vertex in arms_object.data.vertices:
 groups=[g for g in vertex.groups if arm_groups[g.group] in rig.pose.bones]
 if not groups:continue
 group=max(groups,key=lambda g:g.weight).group
 arm_segments.setdefault(arm_groups[group],[]).append(vertex.index)
# Let the new shoulder panels follow the nearby actual shoulder skin. The old
# free spine-only input was suitable for a cloth solver, not a fitted garment.
sc.frame_set(0);bpy.context.view_layer.update();receivers=[bpy.data.objects[n] for n in ('Varangian_Armour_Torso','Varangian_Helmet_Coif','Varangian_Armour_BG','Male_Peasant_Arms')]
receiver_points={o.name:surface(o) for o in receivers};ids=[];kd=KDTree(sum(len(v) for v in receiver_points.values()))
maskmods=[m for m in arms_object.modifiers if m.type=='MASK' and m.show_viewport]
for m in maskmods:m.show_viewport=False
bpy.context.view_layer.update();arm_base=surface(arms_object)
assert len(arm_base)==len(arms_object.data.vertices)
for m in maskmods:m.show_viewport=True
bpy.context.view_layer.update();arm_kd=KDTree(len(arm_base))
for i,p in enumerate(arm_base):arm_kd.insert(p,i)
arm_kd.balance();arm_original_ids=[]
for p in receiver_points[arms_object.name]:
 _,i,d=arm_kd.find(p);assert d<2e-6,d;arm_original_ids.append(i)
actual_arm_segments={name:[j for j,i in enumerate(arm_original_ids) if i in set(indices)] for name,indices in arm_segments.items()}
print('ACTUAL_ARM_SEGMENTS',{n:len(ids) for n,ids in actual_arm_segments.items()},flush=True)
for receiver in receivers:
 mapping=arm_original_ids if receiver==arms_object else list(range(len(receiver.data.vertices)))
 assert len(receiver_points[receiver.name])==len(mapping)
 for i,p in enumerate(receiver_points[receiver.name]):kd.insert(p,len(ids));ids.append((receiver,mapping[i]))
kd.balance();rest={b.name:rig.matrix_world@b.matrix_local for b in rig.data.bones}
wrap=next(o for o in cloth if 'Shoulder wrap' in o.name);world=surface(wrap);wrap.vertex_groups.clear()
for i,p in enumerate(world):
 _,idx,_=kd.find(p);receiver,j=ids[idx];names={g.index:g.name for g in receiver.vertex_groups};weights=[(names[g.group],g.weight) for g in receiver.data.vertices[j].groups if g.weight>1e-6 and names[g.group] in rest]
 if REVISION=='r12':
  proximal={}
  for n,w in weights:
   if any(part in n for part in ('lowerarm','hand','thumb','index','middle','ring','pinky')):n='upperarm_'+n.rsplit('_',1)[-1]
   proximal[n]=proximal.get(n,0)+w
  weights=list(proximal.items())
 total=sum(w for n,w in weights);assert total>0;weights=[(n,w/total) for n,w in weights]
 deform=sum(((rig.matrix_world@rig.pose.bones[n].matrix)@rest[n].inverted()*w for n,w in weights),Matrix.Identity(4)*0)
 wrap.data.vertices[i].co=deform.inverted()@p
 for n,w in weights:
  group=wrap.vertex_groups.get(n) or wrap.vertex_groups.new(name=n);group.add([i],w,'REPLACE')
body_segments={}
for body_name in ('Varangian_Armour_Torso','Varangian_Armour_BG'):
 body=bpy.data.objects[body_name];assert len(surface(body))==len(body.data.vertices)
 groups={g.index:g.name for g in body.vertex_groups};segments={}
 for vertex in body.data.vertices:
  actual=[g for g in vertex.groups if groups[g.group] in rig.pose.bones];assert actual
  n=groups[max(actual,key=lambda g:g.weight).group]
  label=n if 'arm' in n.lower() or 'hand' in n.lower() else 'core'
  segments.setdefault(label,[]).append(vertex.index)
 body_segments[body_name]=segments
 print('ARMOR_COLLISION_SEGMENTS',body_name,{n:len(ids) for n,ids in segments.items()},flush=True)
samples={o.name:[] for o in cloth};maxshift={o.name:0 for o in cloth};start=time.time()
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;ci=chest.inverted()
 trees=[]
 for body_name,segments in body_segments.items():
  visible=surface(bpy.data.objects[body_name])
  for ids in segments.values():
   if len(ids)>12:trees.append(hull([visible[i] for i in ids]))
 trees.append(hull(surface(bpy.data.objects['Cloth collision only | rigid Head mail envelope'])+surface(bpy.data.objects['Varangian_Helmet_Coif'])))
 arms=surface(arms_object)
 for name,indices in actual_arm_segments.items():
  if len(indices)>12 and ('arm' in name.lower() or 'hand' in name.lower()):trees.append(hull([arms[i] for i in indices]))
 trees.append(hull(surface(bpy.data.objects['Varangian_Core_sword_shield_Shield'])))
 if REVISION=='r12':
  for n in ('Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension'):trees.append(hull(surface(bpy.data.objects[n])))
 for o in cloth:
  initial=surface(o);points=[p.copy() for p in initial];triangles=[tuple(p.vertices) for p in o.data.polygons]
  # Convex full body envelopes establish an outward direction; iterated vertex
  # and polygon-center constraints prevent edges cutting through convex corners.
  for iteration in range(10):
   moved=0
   for tree,planes,lo,hi in trees:
    for i,p in enumerate(points):
     delta=correction(tree,planes,lo,hi,p,.006)
     if delta is not None:points[i]=p+delta;moved+=1
    for face in triangles:
     p=sum((points[i] for i in face),Vector())/len(face);delta=correction(tree,planes,lo,hi,p,.004)
     if delta is not None:
      for i in face:points[i]+=delta
      moved+=1
   if not moved:break
  shift=max((p-q).length for p,q in zip(points,initial));assert shift<.2,('Fitted display exceeds bounded20cm correction',f,o.name,shift)
  maxshift[o.name]=max(maxshift[o.name],shift)
  samples[o.name].append([list(p) for p in points])
 if f%12==0:print('FITTED_DISPLAY',f,round(time.time()-start,1),maxshift,flush=True)
sc.frame_set(0);root0=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-root0
for o in cloth:
 data=[[Vector(p) for p in row] for row in samples[o.name]]
 # Close exactly in moving-root coordinates. Average the neighboring cloth
 # velocities, distributing the sub-centimeter correction over six frames.
 data[-1]=[p+travel for p in data[0]]
 for i in range(len(data[0])):
  v=((data[1][i]-data[0][i])+(data[-1][i]-data[-2][i]))*.5
  a=data[0][i]+v-data[1][i];b=data[-1][i]-v-data[-2][i]
  for j in range(1,7):
   w=(1-(j-1)/6)**2;data[j][i]+=a*w;data[-1-j][i]+=b*w
 for m in list(o.modifiers):
  if m.type in ('CLOTH','ARMATURE'):o.modifiers.remove(m)
 o.shape_key_clear();o.vertex_groups.clear();o.matrix_world=Matrix.Identity(4)
 basis=o.shape_key_add(name='Fitted display basis')
 for v,p in zip(basis.data,data[0]):v.co=p
 for f,points in enumerate(data):
  k=o.shape_key_add(name=f'Native cloth {f:03}')
  for v,p in zip(k.data,points):v.co=p
  k.value=0;k.keyframe_insert('value',frame=f-1);k.value=1;k.keyframe_insert('value',frame=f);k.value=0;k.keyframe_insert('value',frame=f+1)
 for fc in o.data.shape_keys.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 for m in o.modifiers:
  if m.type=='SOLIDIFY':m.show_viewport=True;m.show_render=True
 o['motion_method']='Constrained fitted display from clean native skinning; exact moving-root loop closure. R10 raw physics preserved separately.'
sc.frame_start=0;sc.frame_end=144;sc.render.fps=30;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/f'Varangian_Sword_Climb_Fitted_Cloak_{REVISION.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for n in ('climb_setup.json','mail_collision_recipe.json'):shutil.copy2(prior/n,OUT/n)
record('manifest.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=candidate.name,candidate_sha256=sha(candidate),frames=[0,144],fps=30,cloth='Constrained fitted display; raw native physics preserved in R10. Pending contact and visual inspection.',ground_shadow=False,shield_back_clearance_m=.020,author_review='pending',physics_proxy_used=False))
record('fitting_receipt.json',dict(input_setup_sha256=sha(prior/'Native_Cloth_Setup_R1.blend'),maximum_fit_shift_m=maxshift,method='Clean skinned input, actual torso/arms/head/shield convex constraints, rendered thickness6mm vertex/4mm face margin, loop velocity averaged over six frames. No claim of native unmodified physics. No original body, sheath or finger edits.',seconds=time.time()-start))
