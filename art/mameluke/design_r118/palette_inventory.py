"""Read exact approved native palette slots; no geometry, render or source save."""
from pathlib import Path
import json,hashlib,bpy
H=Path(__file__).parent;catalog=json.loads((H.parent/'appearances/approved.json').read_text());records=[]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for row in catalog['appearances']:
 assert Path(row['scene']).exists() and sha(row['scene'])==row['scene_sha256'],row['scene'];bpy.ops.wm.open_mainfile(filepath=row['scene']);bpy.context.scene.frame_set(1)
 if row['armor_style']=='scale_mail':
  recipe=H.parent/row['recipe_relative_to_unit'];assert sha(recipe)==row['recipe_sha256'];r=json.loads(recipe.read_text());bindings=r['registry'][row['palette_key']]['bindings']
  for b in bindings:slot=bpy.data.objects[b['object']].material_slots[b['slot']];slot.link='OBJECT';slot.material=bpy.data.materials[b['material']]
 bindings=[]
 coordinate_frames={}
 def coordinates(tree,path=()):
  result=[]
  for node in tree.nodes:
   if node.type=='TEX_COORD' and node.object:result.append({'path':list(path+(node.name,)),'object':node.object.name})
   if node.type=='GROUP' and node.node_tree:result+=coordinates(node.node_tree,path+(node.name,))
  return result
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE']:continue
  for index,slot in enumerate(ob.material_slots):
   if slot.material:
    bindings.append({'object':ob.name,'slot':index,'material':slot.material.name,'visible':not ob.hide_render})
    if slot.material.use_nodes:coordinate_frames[slot.material.name]=coordinates(slot.material.node_tree)
 records.append({'id':row['id'],'style':'scale' if row['armor_style']=='scale_mail' else 'lamellar','finish':row['finish'],'trim':row['trim'],'source':row,'bindings':bindings,'coordinate_frames':coordinate_frames});(H/'palette_slots_with_coords.json').write_text(json.dumps(records,indent=2)+'\n');print('## palette inventory',row['id'],len(bindings),flush=True)
