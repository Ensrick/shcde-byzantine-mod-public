from pathlib import Path
import bpy,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
rec=json.loads((H.parent/'scale_actions_r94/downward_scene_receipt.json').read_text(encoding='utf8'))
p=R/rec['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
def related(o):
 while o:
  if o.name=='Cataphract_Shield':return True
  o=o.parent
 return False
rows=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH':
  rows.append({'name':o.name,'visible':not o.hide_render and not o.hide_get(),'shield_related':related(o),'parent':o.parent.name if o.parent else None,'vertices':len(o.data.vertices),'materials':[m.name if m else None for m in o.data.materials],'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]})
(H/'inventory.json').write_text(json.dumps({'source':rec['scene'],'source_sha256':rec['scene_sha256'],'meshes':rows},indent=2)+'\n',encoding='utf8')
print('## visible',[(r['name'],r['vertices'],r['shield_related']) for r in rows if r['visible']],flush=True)
print('## shield-related',[(r['name'],r['visible']) for r in rows if r['shield_related']],flush=True)
