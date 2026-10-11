"""Isolated current rigid shields; no actor, action or production-loader edits."""
from pathlib import Path
import json,hashlib,sys,bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'/'trial_c';W.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
receipt=json.loads((R/'art/cataphract/review/movement_shields_r77/scene_receipt.json').read_text(encoding='utf8'));source=R/receipt['scene'];assert sha(source)==receipt['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update();carrier=bpy.data.objects['Cataphract_Shield'];dg=bpy.context.evaluated_depsgraph_get();entries=[];refs={}
coordinate_objects={n.object.name for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_COORD' and n.object is not None and (n.object==carrier or any(n.object.name in v['all_objects'] for v in receipt['variants']))}
original_meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};original_mats={m.name:c.material_hash(m) for m in bpy.data.materials}
for index,v in enumerate(receipt['variants']):
 root=bpy.data.objects.new('R100_Shield_Anchor_'+str(index),None);scene.collection.objects.link(root);root['shield_variant_key']=v['key'];root['source_scene_sha256']=receipt['scene_sha256'];root['frame_contract']='Original Cataphract_Shield carrier-local rigid geometry; no actor or release action.'
 root.matrix_world=Matrix.Identity(4);parts=[];mats={};expected={};images=[]
 for j,name in enumerate(v['parts']):
  src=bpy.data.objects[name];e=src.evaluated_get(dg);local=carrier.matrix_world.inverted()@e.matrix_world
  mesh=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg)
  ob=bpy.data.objects.new(f'R100_Shield_{index:02d}_Part_{j}',mesh);scene.collection.objects.link(ob);ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=local;parts.append(ob)
  for i,slot in enumerate(src.material_slots):
   sm=slot.material
   if sm is None:continue
   if sm.name not in mats:
    m=sm.copy();m.name=f'R100_{index:02d}_'+sm.name;m.use_fake_user=False
    if m.animation_data:m.animation_data_clear()
    if m.use_nodes:
     for n in m.node_tree.nodes:
      if n.type=='TEX_COORD' and n.object is not None:
       assert np.abs(np.array(n.object.matrix_world)-np.array(carrier.matrix_world)).max()<1e-7,(sm.name,n.object.name,'different coordinate frame');n.object=root
      if n.type=='TEX_IMAGE' and n.image:
       assert n.image.packed_file or Path(bpy.path.abspath(n.image.filepath)).is_file(),n.image.name
       if not n.image.packed_file:n.image.pack()
       images.append({'name':n.image.name,'packed':bool(n.image.packed_file)})
    assert c.material_hash(m)==c.material_hash(sm),sm.name
    mats[sm.name]=m
   mesh.materials[i]=mats[sm.name];ob.material_slots[i].link='DATA'
  xyz,tri=gk.world_mesh(src);desired=(np.column_stack([xyz,np.ones(len(xyz))])@np.array(carrier.matrix_world.inverted()).T)[:,:3]
  bpy.context.view_layer.update();got,gottri=gk.world_mesh(ob);err=float(np.abs(got-desired).max());assert err<1e-6,(name,err);assert np.array_equal(tri,gottri)
  expected[ob.name]={'mesh_hash':c.mesh_hash(ob),'source_part':name,'local_maximum_error_m':err,'uv_layers':list(mesh.uv_layers.keys()),'has_custom_normals':mesh.has_custom_normals}
  refs[name]=got.copy()
 dest=W/'libraries'/v['key'].split('/')[0]/(v['key'].split('/')[1]+'.blend');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
 bpy.data.libraries.write(str(dest),{root,*parts},fake_user=True,compress=True)
 entries.append({'key':v['key'],'shape':v['shape'],'library':dest.relative_to(R).as_posix(),'sha256':sha(dest),'anchor':root.name,'parts':[o.name for o in parts],'mesh_checks':expected,'materials':{m.name:c.material_hash(m) for m in mats.values()},'images':images})
 for ob in parts:ob.hide_render=True
 print('## R100 library',v['key'],flush=True)
# Source-only full native motion geometry agreement. No current actor retarget/contact claim.
maxerr=0.;poses=0
for frame in np.arange(0,128.0001,.5):
 scene.frame_set(int(frame),subframe=float(frame)%1);bpy.context.view_layer.update();inv=np.array(carrier.matrix_world.inverted())
 for n in coordinate_objects:assert np.abs(np.array(bpy.data.objects[n].matrix_world)-np.array(carrier.matrix_world)).max()<1e-7,(frame,n,'coordinate-frame drift')
 for name,expected in refs.items():
  xyz,tri=gk.world_mesh(bpy.data.objects[name]);got=(np.column_stack([xyz,np.ones(len(xyz))])@inv.T)[:,:3];err=float(np.abs(got-expected).max());maxerr=max(maxerr,err);assert err<2e-6,(frame,name,err);poses+=1
assert all(c.mesh_hash(bpy.data.objects[n])==d for n,d in original_meshes.items())
assert all(c.material_hash(bpy.data.materials[n])==d for n,d in original_mats.items())
assert sha(source)==receipt['scene_sha256']
(H/'catalog.json').write_text(json.dumps({'schema':1,'source':receipt['scene'],'source_sha256':receipt['scene_sha256'],'entries':entries,'scope':'Native evaluated shield gear only, not a replacement production catalog or actor.'},indent=2)+'\n',encoding='utf8')
(H/'package_receipt.json').write_text(json.dumps({'libraries':16,'source_shield_surface_samples':poses,'source_native_phases':257,'maximum_carrier_local_motion_error_m':maxerr,'original_mesh_material_signatures_unchanged':True,'source_file_unchanged':True,'texture_coordinate_objects_checked_every_phase':sorted(coordinate_objects),'limits':'Full original R77 shield geometry preservation only; old source rider is excluded. Fresh current actor/contact/mask/export/game checks remain separate.'},indent=2)+'\n',encoding='utf8')
print('## R100 sixteen current gear packages and257 source-motion phases checked',flush=True)
