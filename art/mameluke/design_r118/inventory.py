from pathlib import Path
import json,bpy,hashlib
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118');O.mkdir(exist_ok=True);registry=json.loads((H.parent/'appearances/approved.json').read_text());out={}
for style,row in json.loads((H.parent/'design_r108/CURRENT_REVIEW.json').read_text())['native_banks'].items():
 bpy.ops.wm.open_mainfile(filepath=row['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();objects=[];materials={}
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
  slots=[]
  for slot in ob.material_slots:
   m=slot.material;slots.append(m.name if m else None)
   if m and m.name not in materials:
    nodes=[]
    if m.use_nodes:
     for node in m.node_tree.nodes:
      nodes.append({'name':node.name,'type':node.type,'label':node.label,'image':node.image.name if node.type=='TEX_IMAGE' and node.image else None,'rgb':list(node.outputs[0].default_value) if node.type=='RGB' else None,'base_color':list(node.inputs['Base Color'].default_value) if node.type=='BSDF_PRINCIPLED' else None,'base_linked':bool(node.inputs['Base Color'].is_linked) if node.type=='BSDF_PRINCIPLED' else None})
    materials[m.name]={'properties':{k:str(m[k]) for k in m.keys()},'nodes':nodes}
  objects.append({'name':ob.name,'slots':slots})
 out[style]={'source':row,'objects':objects,'materials':materials,'scene_properties':{k:str(bpy.context.scene[k])[:400] for k in bpy.context.scene.keys() if 'palette' in k.lower() or 'appearance' in k.lower()}}
(H/'inventory.json').write_text(json.dumps(out,indent=2)+'\n');print('## two current-outfit palette inventories captured',flush=True)
