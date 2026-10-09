"""Accepted shield geometry only; keep the approved mounted action intact."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=json.loads((H/'case.json').read_text(encoding='utf-8'))
source=R/case['source'];assert sha(source)==case['source_sha256']
old=json.loads((R/case['shield_master_receipt']).read_text(encoding='utf-8'));master=Path(old['scene']);assert sha(master)==case['shield_master_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
original=set(bpy.data.objects);assets={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
carrier=bpy.data.objects['Cataphract_Shield'];before=set(bpy.data.objects)
names=tuple(n for item in old['variants'] for n in item['all_objects'])
mutable_names=list(names)
with bpy.data.libraries.load(str(master),link=False) as (src,dst):
 assert all(n in src.objects for n in names);dst.objects=mutable_names
legacy_map=dict(zip(mutable_names,dst.objects))
assert all(n not in legacy_map for n in names),'Failed to reproduce mutable native import-name alias'
keep=set(dst.objects);mapping=dict(zip(names,dst.objects));variants=[]
assert set(mapping)==set(names) and all(mapping[n] is not None for n in names)
for index,item in enumerate(old['variants']):
 objects=[mapping[n] for n in item['all_objects']];parts=[mapping[n] for n in item['parts']]
 if item['shape']=='teardrop':
  anchor=objects[0];anchor.parent=carrier;anchor.matrix_parent_inverse=Matrix.Identity(4);anchor.matrix_basis=Matrix.Identity(4)
 else:
  for o in objects:
   basis=o.matrix_basis.copy();inv=o.matrix_parent_inverse.copy();o.parent=carrier;o.matrix_parent_inverse=inv;o.matrix_basis=basis
 for j,o in enumerate(objects):
  scene.collection.objects.link(o);o.name=f'R75_{index:02d}_{j:02d}'
  o.animation_data_clear();o.hide_viewport=False;o.hide_render=True;o.hide_set(False)
 variants.append({'key':item['key'],'shape':item['shape'],'parts':[o.name for o in parts],'all_objects':[o.name for o in objects],'master_original_names':item['all_objects']})
for o in list(bpy.data.objects):
 if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
hidden=[]
for o in original:
 if 'Cataphract_Round_' in o.name and o.type=='MESH' and not o.hide_render:
  hidden.append(o.name);o.hide_render=True
assert hidden
for item in variants:
 for n in item['parts']:bpy.data.objects[n].hide_render=item['key']!='almond_kite/chevrons_white'
bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in assets.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items())
local=[]
for i,item in enumerate(variants):
 values={}
 for j,n in enumerate(item['parts']):
  o=bpy.data.objects[n];v,t=gk.world_mesh(o);inv=np.array(carrier.matrix_world.inverted())
  values[f'{j}_vertices']=(np.column_stack([v,np.ones(len(v))])@inv.T)[:,:3];values[f'{j}_triangles']=t
 np.savez_compressed(W/f'local_{i:02d}.npz',**values)
 local.append({n:c.mesh_hash(bpy.data.objects[n]) for n in item['parts']})
# Keep imported appearances, including temporarily unused shader/image assets.
for m in bpy.data.materials:m.use_fake_user=True
for im in bpy.data.images:im.use_fake_user=True
dest=W/'Cataphract_Cheer_Shields_R75_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'scene':dest.relative_to(R).as_posix(),'scene_sha256':sha(dest),'source_sha256':case['source_sha256'],'shield_master_sha256':case['shield_master_sha256'],'variants':variants,'original_source_meshes':assets,'original_source_materials':materials,'imported_shield_meshes':local,'source_render_parts_hidden':hidden,'fps':40,'period_frames':180,'status':'PROPOSED complete cheer shield compatibility; check/review pending','scope':'Accepted shield shapes/patterns fitted to the existing native carrier; R72 release-only ground fit not used. All original source meshes/material values preserved.'}
receipt['library_mapping_regression']={'actual_native_requested_names':len(names),'legacy_missing_name_keys':len(names),'immutable_name_map_correct':True}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('## R75 saved16 accepted shield appearances on unchanged mounted cheer',flush=True)
