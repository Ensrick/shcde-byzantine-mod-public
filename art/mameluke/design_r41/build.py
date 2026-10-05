"""Approved R40 carried kit on all ten finishes, matched metal trim."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common as c
kit=json.loads((H.parent/'design_r40/manifest.json').read_text());assert c.sha(kit['candidate'])==kit['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=kit['candidate']);bpy.context.view_layer.update()
kit_world={n:bpy.data.objects[n].matrix_world.copy() for n in kit['added_objects']}
sources=[]
for revision in (33,34,37,36):
 for v in json.loads((H.parent/f'design_r{revision}/manifest.json').read_text())['variants']:
  trim=v.get('trim','silver' if revision==34 else 'gold')
  finish=v['finish']
  if finish.endswith('_'+trim):finish=finish[:-len(trim)-1]
  sources.append({**v,'finish':finish,'trim':trim})
assert len(sources)==10
D=Path('D:/CodexArt/shcde-mameluke-design/design_r41');D.mkdir(parents=True,exist_ok=True)
variants=[]
for v in sources:
 src=Path(v['candidate']);assert c.sha(src)==v['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
 before=set(bpy.data.objects.keys());orig_images=set(bpy.data.images.keys())
 existing_images={hashlib.sha256(im.packed_file.data).hexdigest():im for im in bpy.data.images if im.packed_file}
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 trim_mat=bpy.data.objects['Cataphract_R10_Hind_Leather_Hem'].material_slots[0].material
 palette_node=trim_mat.node_tree.nodes['Source armor edging grain into gold R15']
 palette=[list(palette_node.inputs[i].default_value) for i in (1,2)]
 # Blender replaces the assigned list entries with datablocks on exit.
 # Pass a copy so our semantic string-name inventory remains immutable.
 with bpy.data.libraries.load(kit['candidate'],link=False) as (a,b):b.objects=list(kit['added_objects'])
 for ob in b.objects:
  assert ob.name in kit['added_objects'],ob.name
  bpy.context.scene.collection.objects.link(ob);ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='pelvis'
 bpy.context.view_layer.update()
 for ob in b.objects:ob.matrix_world=kit_world[ob.name]
 for ob in list(bpy.data.objects):
  if ob.name not in before and ob.name not in kit['added_objects']:bpy.data.objects.remove(ob,do_unlink=True)
 # Reuse identical packed source maps: never replace original texture bytes.
 for im in list(bpy.data.images):
  if im.name in orig_images or not im.packed_file:continue
  h=hashlib.sha256(im.packed_file.data).hexdigest()
  if h in existing_images:im.user_remap(existing_images[h]);bpy.data.images.remove(im)
 changes=[]
 for name,role in [(c.CASE,'scabbard'),(c.RINGS[0],'ring1'),(c.RINGS[1],'ring2'),(c.LIP,'bow_case_lip')]:
  changes.append(c.recolor(bpy.data.objects[name],v['trim'],palette,role))
 changes.append(c.recolor(bpy.data.objects[c.SWORD],v['trim'],palette,'hilt',hilt=True))
 bpy.context.view_layer.update()
 for name,world in kit_world.items():assert c.gk.matrix_error(bpy.data.objects[name].matrix_world,world)<1e-6,name
 bpy.ops.file.pack_all()
 dest=D/f'Mameluke_{v["finish"]}_{v["trim"]}_Matched_Kit_Isolated_Hilt_R41.blend';assert not dest.exists()
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({'finish':v['finish'],'trim':v['trim'],'source':str(src),'source_sha256':c.sha(src),'candidate':str(dest),'candidate_sha256':c.sha(dest),'changes':changes,'trim_palette_source':trim_mat.name,'palette':palette})
 print('## R41 saved',v['finish'],v['trim'],flush=True)
m={'variants':variants,'kit_source':kit['candidate'],'kit_source_sha256':kit['candidate_sha256'],'kit_objects':kit['added_objects'],
 'native_bow_source':kit['native_bow_source'],'native_bow_source_sha256':kit['native_bow_source_sha256'],'native_bow_data':kit['native_bow_data'],'native_bow_data_sha256':kit['native_bow_data_sha256'],'bow_object':kit['bow_object'],
 'review_directory':str(D/'review'),'scope':'All ten existing armor finishes retain exact original model/pose/materials except a copied hilt shader and nondeforming FACE region attribute. Append approved R40 kit unchanged in geometry/placement; match scabbard/rings/case lip and hilt metal to actual armor trim palette. Blade and grip retain native maps.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
