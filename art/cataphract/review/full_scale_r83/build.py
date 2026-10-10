"""Full original scale set, anatomical bind-space fitting; no Vanguard meshes."""
from pathlib import Path
import bpy,sys,json,math,numpy as np
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
source=R/'art/cataphract/review/shield_elbow_r81/_work/Cataphract_Shield_Elbow_R81_Static.blend'
assert c.sha(source)=='0aa9b3c2f1b3a2b1cbab54b05f1875a5512be22b4e6e2ddbd0751c7cd7a8a9c1'
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
raw={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in scene.objects};rig_hash=c.rig_hash(rig)
rec=json.loads((H/'original_receipt.json').read_text(encoding='utf-8'));original=R/rec['scene'];assert c.sha(original)==rec['scene_sha256']
before=set(bpy.data.objects);names=['Torso','boots','Helm']
with bpy.data.libraries.load(str(original),link=False) as (src,dst):dst.objects=list(names)
parts=list(dst.objects);inventory=json.loads((R/'art/fire_siphoner/carry_candidate/scaled_inventory.json').read_text())
# Reference skin coordinates are the original native bind-space meshes, not the
# previously trimmed Vanguard outfit. The approved pose is never moved to fit.
trees={};data={}
for key,name in [('body','Male_Peasant_Body'),('arms','Male_Peasant_Arms'),('legs','Male_Peasant_Legs'),('feet','Male_Peasant_Feet')]:
 o=bpy.data.objects[name];tree=KDTree(len(o.data.vertices));weights=[]
 for v in o.data.vertices:
  tree.insert(v.co,v.index);weights.append({o.vertex_groups[g.group].name:g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones})
 tree.balance();trees[key]=tree;data[key]=weights
source_z=[-1,-.87,-.50,.10,.60,.73,1];target_z=[0,.078,.488,.874,1.30,1.403,1.665]
def body_point(q):
 z=float(np.interp(q.z,source_z,target_z));factor=float(np.interp(q.z,[-1,-.50,.1],[.60,.72,.9]))
 return Vector((q.x*factor,q.y*.74+.025,z))
def segment(q,a,b,u,v):
 d=b-a;t=(q-a).dot(d)/d.length_squared;perp=q-a-t*d;td=v-u
 rot=d.rotation_difference(td)
 return u+t*td+(rot@perp)*.76
def arm_point(q,side):
 sign=1 if side=='l' else -1
 a=Vector((sign*.235,0,.60));e=Vector((sign*.36,0,.285));w=Vector((sign*.422,0,.105))
 upper=rig.data.bones['upperarm_'+side];lower=rig.data.bones['lowerarm_'+side]
 p1=segment(q,a,e,upper.head_local,upper.tail_local);p2=segment(q,e,w,lower.head_local,lower.tail_local)
 blend=float(np.clip((.34-q.z)/.105,0,1))
 return p1.lerp(p2,blend)
rows=[];mask_records=[]
for name,o in zip(names,parts):
 scene.collection.objects.link(o);o.name='Cataphract_R83_Full_Original_'+name;o.animation_data_clear();o.parent=None
 # Original vertices remain one-to-one with original source components. Stored
 # source transforms normalize DAE units; +Y original front becomes -Y actor.
 inv=next(x for x in inventory if x['name']==name);assert len(o.data.vertices)==inv['vertices']
 component_of={v:i for i,co in enumerate(inv['components']) for v in co['ids']};assert len(component_of)==len(o.data.vertices)
 # DAE units live in the original object's matrix, not vertex coordinates.
 # The source-review matrix already applied 100x unit normalization and turn.
 source_matrix=Matrix(next(p for p in rec['parts'] if p['object']==name)['matrix'])
 sourcecoords=[Matrix.Translation((0,0,-1))@source_matrix@v.co for v in o.data.vertices]
 assert max(abs(value) for q in sourcecoords for value in q)<1.2,'Source units are not normalized'
 groups={};kept=[];glove=[];distance=[]
 for v,q in zip(o.data.vertices,sourcecoords):
  comp=inv['components'][component_of[v.index]];lo,hi=[Vector(x)*100 for x in comp['bounds']];center=(lo+hi)*.5
  isarm=name!='Helm' and abs(center.x)>.25 and center.z>-.2
  isglove=name=='boots' and lo.z>-.20 and hi.z<.18
  side='l' if q.x>=0 else 'r'
  if name=='Helm':
   point=Vector((q.x*.80,q.y*.85,float(np.interp(q.z,[.70,1],[1.40,1.665]))));weights={'Head':1};dist=0
  elif isarm:
   point=arm_point(q,side);tree=trees['arms'];key='arms'
   allowed={'upperarm_'+side,'lowerarm_'+side,'hand_'+side}
   weights={};near=tree.find_n(point,4);dist=near[0][2]
   for _,idx,d in near:
    for n,value in data[key][idx].items():
     if n in allowed:weights[n]=weights.get(n,0)+value/max(d,.005)**2
   if not weights:weights={('upperarm_' if q.z>.31 else 'lowerarm_')+side:1}
  else:
   point=body_point(q);key='feet' if name=='boots' and q.z<-.50 else ('legs' if q.z<-.25 else 'body');tree=trees[key]
   near=tree.find_n(point,4);dist=near[0][2];weights={}
   for _,idx,d in near:
    for n,value in data[key][idx].items():
     if n in {'pelvis','spine_01','spine_02','spine_03','neck_01','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r'}:
      weights[n]=weights.get(n,0)+value/max(d,.005)**2
   if not weights:weights={'pelvis':1}
  total=sum(weights.values());assert total>0
  for n,value in weights.items():
   group=groups.get(n)
   if group is None:group=o.vertex_groups.new(name=n);groups[n]=group
   group.add([v.index],value/total,'REPLACE')
  v.co=point;distance.append(dist)
  (glove if isglove else kept).append(v.index)
 o.matrix_world=Matrix.Identity(4);o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
 for mod in list(o.modifiers):o.modifiers.remove(mod)
 if glove:
  # Preserve full original source gloves in the native mesh; rendered mounted
  # grip uses the existing original fist instead of open donor fingers.
  m=o.vertex_groups.new(name='R83_Armor_Outside_Original_Open_Gloves');m.add(kept,1,'REPLACE');mod=o.modifiers.new('Original fists retained; donor gloves stored intact','MASK');mod.vertex_group=m.name;mod.threshold=.5
  mask_records.append({'object':o.name,'source_glove_vertices_hidden_only':len(glove),'reason':'Original open-finger donor gloves are incompatible with approved weapon/shield fists. Mesh, UV and all source components retained; approved Cataphract fists remain visible.'})
 mod=o.modifiers.new('Original full armor fitted to native body','ARMATURE');mod.object=rig
 o.hide_render=False;o.hide_viewport=False;o.hide_set(False);bpy.context.view_layer.update()
 vv,tt=gk.world_mesh(o);assert len(vv)>100
 assert np.max(np.abs(vv))<3.0,(o.name,'implausible mounted armor envelope')
 rows.append({'object':o.name,'source_object':name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'all_source_components':len(inv['components']),'raw_mesh_sha256':c.mesh_hash(o),'materials':[m.name for m in o.data.materials],'world_bounds':[vv.min(axis=0).tolist(),vv.max(axis=0).tolist()],'nearest_bind_surface_distance_p95':float(np.percentile(distance,95))})
hidden=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Helmet','Cataphract_Plume','Byzantine_Mail_Front_Slit_Liner']
for n in hidden:bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_viewport=True
for ob in list(set(bpy.data.objects)-before-set(parts)):bpy.data.objects.remove(ob,do_unlink=True)
bpy.context.view_layer.update();assert c.rig_hash(rig)==rig_hash
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in raw.items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items())
for n,st in states.items():
 allowed=dict(st)
 if n in hidden:allowed['hide_render']=True;allowed['hide_viewport']=True
 assert c.state(bpy.data.objects[n])==allowed,n
for m in bpy.data.materials:m.use_fake_user=True
for a in bpy.data.actions:a.use_fake_user=True
dest=W/'Cataphract_Full_Original_Scale_R83_Static.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(H/'scene_receipt.json').write_text(json.dumps({'status':'PROPOSED full-original armor mounted static fit; not complete-action or in-game acceptance','scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'source_scene':source.relative_to(R).as_posix(),'source_sha256':c.sha(source),'original_armor_receipt':'original_receipt.json','outfit_parts':rows,'all_original_armor_vertices':sum(x['vertices'] for x in rows),'all_original_armor_faces':sum(x['faces'] for x in rows),'no_source_component_deleted':True,'source_glove_masks':mask_records,'old_outfit_hidden':hidden,'original_mesh_hashes':raw,'original_material_hashes':materials,'original_rig_hash':rig_hash,'original_object_states':states,'scope':'Separate static fitting only. Original native fists and approved shield/weapon poses unchanged. Armor, helmet and all textures come directly from original full Nordwar asset, not Vanguard. Motion, seated skirt/cuff contacts and full action cloth pending.'},indent=2)+'\n',encoding='utf-8')
print('## Full original set saved',rows,flush=True)
