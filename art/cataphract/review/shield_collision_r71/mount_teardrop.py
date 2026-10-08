"""Append only accepted shield geometry/materials; never donor rider/rig."""
from intake import *
import bpy
from mathutils import Matrix

def mount(key='almond_kite/chevrons_white'):
 catalog=json.loads((R/'art/cataphract/shields/current_review_catalog.json').read_text(encoding='utf-8'))
 e=next(e for e in catalog['entries'] if e['key']==key)
 source=R/e['scene'];assert sha(source)==e['scene_sha256']
 before=set(bpy.data.objects)
 names=['Cataphract_Shield_Anchor','Cataphract_Variant_Board','Cataphract_Variant_Paint']
 with bpy.data.libraries.load(str(source),link=False) as (available,loaded):
  assert all(n in available.objects for n in names);loaded.objects=names
 root,board,paint=loaded.objects
 basis={o:o.matrix_basis.copy() for o in [board,paint]}
 inverse={o:o.matrix_parent_inverse.copy() for o in [board,paint]}
 carrier=bpy.data.objects['Cataphract_Shield']
 for o in bpy.context.scene.objects:
  if 'Cataphract_Round_' in o.name or o.name in names[1:]:o.hide_render=True;o.hide_set(True)
 for o in [root,board,paint]:bpy.context.scene.collection.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.hide_set(False);o.animation_data_clear()
 root.parent=carrier;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4)
 root.name='R71_Teardrop_Anchor'
 for role,o in [('board',board),('paint',paint)]:
  o.parent=root;o.matrix_parent_inverse=inverse[o];o.matrix_basis=basis[o];o.name='R71_Teardrop_'+role
 for o in list(bpy.data.objects):
  if o not in before and o not in [root,board,paint]:bpy.data.objects.remove(o,do_unlink=True)
 bpy.context.view_layer.update()
 return [board,paint],e
