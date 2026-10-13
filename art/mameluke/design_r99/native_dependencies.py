"""Check portability of the actual saved active render assets, read-only."""
from pathlib import Path
import json,hashlib
import bpy
H=Path(__file__).resolve().parent
def sha(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def images(tree,visited):
 if tree is None or tree.as_pointer() in visited:return set()
 visited.add(tree.as_pointer());out=set()
 for node in tree.nodes:
  if node.type=='TEX_IMAGE' and node.image:out.add(node.image)
  if node.type=='GROUP':out.update(images(node.node_tree,visited))
 return out
rows=[]
for kind in ['idle']:
 receipt=json.loads((H/(kind+'_scene_receipt.json')).read_text());assert sha(receipt['scene'])==receipt['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=receipt['scene'])
 materials={slot.material for ob in bpy.context.scene.objects if not ob.hide_render and ob.type in ['MESH','CURVE'] for slot in ob.material_slots if slot.material}
 used=set()
 for material in materials:used.update(images(material.node_tree,set()))
 external=[image.name for image in used if image.source in ['FILE','TILED','SEQUENCE','MOVIE'] and not image.packed_file]
 linked=[ob.name for ob in bpy.context.scene.objects if ob.library or (ob.data and ob.data.library)]
 assert not external and not linked,(kind,external,linked)
 rows.append({'action':kind,'scene_sha256':receipt['scene_sha256'],'visible_materials':len(materials),'actual_used_images':len(used),'packed_file_image_assets':sorted(image.name for image in used if image.packed_file),'unpacked_external_images':external,'linked_scene_objects_or_data':linked,'native_scene_unchanged':sha(receipt['scene'])==receipt['scene_sha256']})
(H/'native_dependencies_receipt.json').write_text(json.dumps({'checks':rows,'scope':'Actual saved visible material image assets and scene-object/data library dependencies; no scene saves. Detailed render-only bow is excluded. This does not make the recipe independent of its original source trees.','author_review':'pending','installed':False},indent=2));print('Native active image assets are packed, and visible objects/data are local for the attentive scene',flush=True)
