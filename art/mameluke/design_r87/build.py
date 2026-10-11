"""Fit actual human-authored full scale outfit; never alter original joints/hands."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
sys.path.insert(0,str(H.parent/'design_r85'));from_correct=None
def geo(o):
 h=hashlib.sha256();m=o.data
 for data,key,n,dtype in [(m.vertices,'co',len(m.vertices)*3,np.float32),(m.edges,'vertices',len(m.edges)*2,np.int32),(m.loops,'vertex_index',len(m.loops),np.int32),(m.polygons,'loop_total',len(m.polygons),np.int32),(m.polygons,'material_index',len(m.polygons),np.int32)]:
  a=np.empty(n,dtype);data.foreach_get(key,a);h.update(a.tobytes())
 for l in m.uv_layers:
  a=np.empty(len(l.data)*2,np.float32);l.data.foreach_get('uv',a);h.update(l.name.encode());h.update(a.tobytes())
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:
   a=np.empty(len(k.data)*3,np.float32);k.data.foreach_get('co',a);h.update(k.name.encode());h.update(a.tobytes())
 h.update(old.c.digest(dict(groups=[g.name for g in o.vertex_groups],weights=[[(q.group,q.weight) for q in v.groups] for v in m.vertices])).encode());return h.hexdigest()
def ac(a):return old.c.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves])
assert old.sha(I['source_scene'])==I['source_sha256'];D=json.loads((H/'donor_inventory.json').read_text());assert old.sha(D['scene'])==D['sha256']
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];original_names={o.name for o in s.objects};basegeo={o.name:geo(o) for o in s.objects if o.type=='MESH'};mats={m.name:old.c.material_hash(m) for m in bpy.data.materials};actions={a.name:ac(a) for a in bpy.data.actions};states={o.name:old.c.state(o) for o in s.objects if o.type in ['MESH','ARMATURE','CURVE']}
for m in bpy.data.materials:m.use_fake_user=True
for a in bpy.data.actions:a.use_fake_user=True
samples=[]
for f in [1,19,37,55,73]:
 s.frame_set(f);bpy.context.view_layer.update();samples.append(dict(frame=f,rigs={o.name:old.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},worlds={o.name:[list(r) for r in o.matrix_world] for o in s.objects if o.name in states}))
s.frame_set(1);bpy.context.view_layer.update()
hidden=['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Byzantine_Mail_Front_Slit_Liner']
for n in hidden:bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_set(True)
with bpy.data.libraries.load(D['scene'],link=False) as (a,b):b.objects=['Torso','boots']
donors=b.objects;di={z['name']:z for z in D['objects']}
target={n:Vector(b.bone.head_local) for n,b in rig.pose.bones.items()}
# Donor's authored A pose: forward +Y, proven by helmet face guard and toes.
# Rotate the full donor to current forward -Y before fitting.
# Original world units and component IDs retained:
# Earlier R86 source-facing identification was wrong; original toe and helmet evidence corrects it.
# Mapping fits garment shoulder/elbow/wrist/hip/knee/ankle landmarks into the
# current native rest skeleton. Rotations belong only to the added garment fit.
donor_joint={'pelvis':Vector((0,0,.0005)),'neck':Vector((0,0,.0071))}
for side,sign in [('l',1),('r',-1)]:
 for k,p in {'upperarm':(.00245,0,.0063),'lowerarm':(.00338,0,.0028),'hand':(.00415,0,-.00065),'thigh':(.00130,0,.00035),'calf':(.00170,0,-.0047),'foot':(.00182,-.00012,-.00880)}.items():donor_joint[k+'_'+side]=Vector((sign*p[0],p[1],p[2]))
def frame(a,b):
 z=(b-a).normalized();y=Vector((0,1,0));y=(y-z*y.dot(z)).normalized();x=y.cross(z).normalized();return Matrix((x,y,z)).transposed()
trunk_scale=np.array([80.,66.,(target['neck_01'].z-.92)/(.0071-.0005)])
def trunk(p):return Vector((p.x*trunk_scale[0],p.y*trunk_scale[1],.92+(p.z-.0005)*trunk_scale[2]))
maps={}
for side in ['l','r']:
 for a,bn in [('upperarm','lowerarm'),('lowerarm','hand'),('thigh','calf'),('calf','foot')]:
  a+='_'+side;bn+='_'+side;dh=donor_joint[a];dt=donor_joint[bn];th=target[a];tt=target[bn];Fd=frame(dh,dt);Ft=frame(th,tt);length=(tt-th).length/(dt-dh).length
  transverse=72. if 'arm' in a else 67.
  maps[a]=(dh,th,Ft@Matrix.Diagonal((transverse,transverse,length))@Fd.transposed())
 for a in ['hand','foot']:
  n=a+'_'+side;prev=('lowerarm' if a=='hand' else 'calf')+'_'+side
  dh,th,M=maps[prev];maps[n]=(donor_joint[n],target[n],M)
def smoothstep(a,b,x):
 t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def trunk_weights(z):
 # Three torso segments preserve the native spine bend; low hem follows pelvis.
 zz=trunk(Vector((0,0,z))).z
 stops=[(.85,'pelvis'),(.995,'spine_01'),(1.13,'spine_02'),(1.30,'spine_03')]
 if zz<=stops[0][0]:return {'pelvis':1.}
 if zz>=stops[-1][0]:return {'spine_03':1.}
 for (a,n),(b,m) in zip(stops,stops[1:]):
  if a<=zz<=b:t=smoothstep(a,b,zz);return {n:1-t,m:t}
def classify(p,obj,component):
 side='l' if p.x>=0 else 'r';sign=1 if p.x>=0 else -1;x=abs(p.x)
 # Component labels stop floating buckles from acquiring a different body region
 # solely because they project outward. This is garment fitting, not rig posing.
 if obj=='boots':region='arm' if component['bounds'][1][2]>-.0035 else 'leg'
 elif component['part_index'] in set(range(57,61))|set(range(73,109)):region='arm'
 elif 137<=component['part_index']<=142:region='shoulder'
 elif component['bounds'][1][2]<.00165 and component['bounds'][0][2]<-.007:region='leg'
 elif component['bounds'][0][0]>.0023 or component['bounds'][1][0]<-.0023:region='arm'
 elif x>.0024 and p.z>.0030:region='shoulder'
 else:region='trunk'
 if region=='trunk':
  q=trunk(p);w=trunk_weights(p.z)
  t=1-smoothstep(-.0022,.0007,p.z)
  if t>0:
   n='thigh_'+side;dh,th,M=maps[n];q=q.lerp(th+M@(p-dh),t);w={k:v*(1-t) for k,v in w.items()};w[n]=w.get(n,0)+t
  return q,w,region
 if region=='shoulder':
  n='upperarm_'+side;dh,th,M=maps[n];q=th+M@(p-dh);t=smoothstep(.0019,.0027,x);return trunk(p).lerp(q,t),{'spine_03':1-t,n:t},region
 if region=='arm':
  # Signed height is monotonic along the donor A-pose arm.
  z=p.z;a='upperarm_'+side;b='lowerarm_'+side;blend=smoothstep(.00225,.00335,z)
  ah,at,am=maps[a];bh,bt,bm=maps[b];qa=at+am@(p-ah);qb=bt+bm@(p-bh);q=qb.lerp(qa,blend);weights={a:blend,b:1-blend}
  t=smoothstep(-.0011,-.00025,z)
  if t<1:
   hn='hand_'+side;hh,ht,hm=maps[hn];q=(ht+hm@(p-hh)).lerp(q,t);weights={k:v*t for k,v in weights.items()};weights[hn]=1-t
  return q,weights,region
 a='thigh_'+side;b='calf_'+side;blend=smoothstep(-.00515,-.00425,p.z)
 ah,at,am=maps[a];bh,bt,bm=maps[b];q=(bt+bm@(p-bh)).lerp(at+am@(p-ah),blend);weights={a:blend,b:1-blend}
 t=smoothstep(-.00925,-.0083,p.z)
 if t<1:
  hn='foot_'+side;hh,ht,hm=maps[hn];q=(ht+hm@(p-hh)).lerp(q,t);weights={k:v*t for k,v in weights.items()};weights[hn]=1-t
 return q,weights,region
fit=[]
print('## R86b original assembly checks captured; fitting frozen donor matrices',flush=True)
for obj,source_name in zip(donors,['Torso','boots']):
 s.collection.objects.link(obj);obj.name='Mameluke_R87_Complete_Nordwar_'+('Coat_Sleeves_Trousers' if source_name=='Torso' else 'Gauntlets_Greaves_Boots')
 # Copy incoming donor so its pristine library data remain independently recoverable.
 obj.data=obj.data.copy();original_world=Matrix.Rotation(np.pi,4,'Z')@Matrix(di[source_name]['matrix']);parts=di[source_name]['parts'];
 for part in parts:
  pp=np.array([original_world@obj.data.vertices[k].co for k in part['ids']]);part['bounds']=[pp.min(0).tolist(),pp.max(0).tolist()]
 for pi,part in enumerate(parts):part['part_index']=pi
 lookup={i:p for p in parts for i in p['ids']};regions={};weights=[];rawpoints={v.index:original_world@v.co for v in obj.data.vertices};olduv=old.c.digest([[list(x.uv) for x in l.data] for l in obj.data.uv_layers])
 for v in obj.data.vertices:
  p=rawpoints[v.index];q,w,region=classify(p,source_name,lookup[v.index]);v.co=q;weights.append(w);regions[region]=regions.get(region,0)+1
 obj.parent=rig;obj.parent_type='OBJECT';obj.matrix_parent_inverse=rig.matrix_world.inverted();obj.matrix_world=rig.matrix_world.copy();obj.modifiers.clear()
 # Original hands stay. Keep only donor forearm/leg equipment; hide donor glove
 # fingers after classification, rather than merging hands or changing their pose.
 keep=[]
 for v,w in zip(obj.data.vertices,weights):
  for n,value in w.items():
   if value<=1e-8:continue
   g=obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n);g.add([v.index],value,'REPLACE')
  original=original_world@donors[['Torso','boots'].index(source_name)].data.vertices[v.index].co if False else None
  if source_name=='boots':
   component=lookup[v.index];is_arm=component['bounds'][1][2]>-.0035
   # distal donor glove shapes are not added: actual original fist is protected.
   if is_arm and rawpoints[v.index].z<-.00035:continue
  keep.append(v.index)
 if source_name=='Torso':
  removed_parts=set() # Complete requested outfit, including belts and medallion.
  keep=[v.index for v in obj.data.vertices if lookup[v.index]['part_index'] not in removed_parts]
 # Native visibility mask is part of the outfit recipe, never a sprite paint fix.
 g=obj.vertex_groups.new(name='R87_Keep_Complete_Outfit_Original_Hands');g.add(keep,1,'REPLACE');mask=obj.modifiers.new('R87_Only_Source_Glove_Fingers_Excluded','MASK');mask.vertex_group=g.name
 ar=obj.modifiers.new('R87_Native_Original_Humanoid_Skin','ARMATURE');ar.object=rig;ar.use_deform_preserve_volume=True
 bind=np.array([v.co[:] for v in obj.data.vertices]);assert np.isfinite(bind).all() and float(np.max(np.abs(bind)))<2.,'Donor scale/world-parent regression'
 print('## R86b fitted',source_name,'bind bounds',bind.min(0).tolist(),bind.max(0).tolist(),flush=True)
 source_mats=[]
 for slot in obj.material_slots:
  mat=slot.material.copy();mat.name='Mameluke_R87_Source_Scale_'+source_name;slot.link='OBJECT';slot.material=mat;nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Alpha'].default_value=1
  # Complete original donor worn PBR maps; finish variants follow design review.
  bs.inputs['Coat Weight'].default_value=.025
  mat['provenance']='Fantasy scaled armor, nordwar, CC BY 4.0; original human-authored full mesh and UV/textures, fit and skin derived for Mameluke. Head is excluded.';source_mats.append(mat.name)
 assert old.c.digest([[list(x.uv) for x in l.data] for l in obj.data.uv_layers])==olduv
 fit.append(dict(object=obj.name,source_object=source_name,source_vertices=len(obj.data.vertices),faces=len(obj.data.polygons),regions=regions,kept_vertices=len(keep),weights_normalized_max_error=max(abs(sum(w.values())-1) for w in weights),materials=source_mats))
# Restore the original body neckline under the head. Only a new private copy
# gets a neck mask/material; all original anatomy and weights remain untouched.
body=bpy.data.objects['Male_Peasant_Body'];neck=body.copy();neck.data=body.data.copy();neck.name='Mameluke_R87_Original_Neck_Continuation';s.collection.objects.link(neck)
neck.hide_render=False;neck.hide_set(False)
neck.data.materials.clear();neck.data.materials.append(bpy.data.objects['CC0_Head_Only'].material_slots[0].material)
for p in neck.data.polygons:p.material_index=0
ids=[v.index for v in neck.data.vertices if v.co.z>=1.30 and abs(v.co.x)<.16]
assert len(ids)>50
vg=neck.vertex_groups.new(name='R87_Original_Anatomical_Neck_Only');vg.add(ids,1,'REPLACE')
mm=neck.modifiers.new('R87_Keep_Original_Neck_Only','MASK');mm.vertex_group=vg.name
neck_report=dict(object=neck.name,source=body.name,selected_vertices=len(ids),source_geometry_preserved=True,source_skin_weights_retained=True)

bpy.context.view_layer.update()
def verify():
 assert {n:geo(bpy.data.objects[n]) for n in basegeo}==basegeo
 for n,h in mats.items():assert old.c.material_hash(bpy.data.materials[n])==h,n
 assert {n:ac(bpy.data.actions[n]) for n in actions}==actions
 assert all(bpy.data.objects[n].hide_render for n in hidden)
 counts=[]
 for sample in samples:
  s=bpy.context.scene;s.frame_set(sample['frame']);bpy.context.view_layer.update();assert {o.name:old.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}==sample['rigs']
  assert {n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in states}==sample['worlds']
  for row in fit:
   o=bpy.data.objects[row['object']];v,t=old.bulk_surface.surface(o);assert len(v)>0 and np.isfinite(np.array(v)).all();lower=np.min(np.array(v),axis=0);upper=np.max(np.array(v),axis=0);assert upper[2]<2.35 and lower[2]>.3 and np.max(np.abs(np.array(v)[:,:2]))<1.2,(o.name,lower.tolist(),upper.tolist());counts.append(dict(frame=sample['frame'],object=o.name,vertices=len(v),triangles=len(t)))
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 for n,st in states.items():
  now=old.c.state(bpy.data.objects[n]);st=dict(st)
  if n in hidden:
   for k in ['hide_render','hide_viewport','hide_set']:now.pop(k,None);st.pop(k,None)
  assert now==st,n
 return dict(original_meshes_exact=len(basegeo),original_materials_exact=len(mats),original_actions_exact=len(actions),original_rig_and_equipment_phases=len(samples),added_garment_surface_samples=counts,scope='New donor garment fit and weights only. Original armor hidden reversibly. No original geometry, hand, joint, motion or material edited.')
checks=verify();dest=O/'Mameluke_R87_Complete_Nordwar_Outfit_Neck_Review.blend';assert not dest.exists();bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);bpy.ops.wm.open_mainfile(filepath=str(dest));reopened=verify()
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=old.sha(dest),source_scene=I['source_scene'],source_sha256=I['source_sha256'],donor_scene=D['scene'],donor_sha256=D['sha256'],fit=fit,hidden=hidden,neck=neck_report,donor_forward='+Y; helmet face opening and boot toes',full_donor_torso_vertices=True,checks=checks,reopened_checks=reopened,author_review='pending',installed=False),indent=2));print('## R86 full donor outfit saved',fit,flush=True)
