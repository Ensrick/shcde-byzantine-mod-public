from pathlib import Path
import bpy,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
rec=json.loads((R/'art/cataphract/review/scale_movement_r92/walk_scene_receipt.json').read_text(encoding='utf8'))
p=R/rec['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(0)
rows=[]
def base_color(mat):
 if mat.node_tree:
  for n in mat.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':return list(n.inputs['Base Color'].default_value)
 return list(mat.diffuse_color)
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render or o.hide_get():continue
 rows.append({'object':o.name,'vertices':len(o.data.vertices),'polygons':len(o.data.polygons),'parent':o.parent.name if o.parent else None,'attributes':[a.name for a in o.data.attributes],'props':dict(o.items()),'materials':[{'name':slot.material.name,'props':dict(slot.material.items()),'base':base_color(slot.material)} for slot in o.material_slots if slot.material]})
(H/'inventory.json').write_text(json.dumps({'source':rec['scene'],'sha256':rec['scene_sha256'],'visible_meshes':rows},indent=2,default=str)+'\n')
print('## Visible team-material inventory',[(r['object'],[(m['name'],m['props']) for m in r['materials'] if m['props'].get('team_colour') or m['props'].get('team_color')]) for r in rows],flush=True)
