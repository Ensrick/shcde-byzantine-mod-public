import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r31/manifest.json').read_text())
src=Path(m['candidate']);assert hashlib.sha256(src.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src))
materials={}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ob.hide_render:continue
 for slot in ob.material_slots:
  mat=slot.material
  if not mat or not mat.use_nodes:continue
  rec=materials.setdefault(mat.name,{'objects':[],'bsdf':[]})
  rec['objects'].append(ob.name)
for name,rec in materials.items():
 for n in bpy.data.materials[name].node_tree.nodes:
  if n.type!='BSDF_PRINCIPLED':continue
  bs={'name':n.name,'inputs':{}}
  for key in ('Base Color','Metallic','Roughness'):
   s=n.inputs[key];v=s.default_value
   bs['inputs'][key]={'value':list(v) if hasattr(v,'__len__') else v,'links':[(l.from_node.name,l.from_socket.name) for l in s.links]}
  rec['bsdf'].append(bs)
 if any(x in name for x in ('Gold_Armor','Darker_Ivory','Helmet_Metal','all-baked','Sword','Shield_Original')):
  rec['nodes']=[{'name':n.name,'type':n.bl_idname,'blend':getattr(n,'blend_type',None),'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,'inputs':[(s.name,list(s.default_value) if hasattr(s.default_value,'__len__') and not isinstance(s.default_value,str) else s.default_value,[(l.from_node.name,l.from_socket.name) for l in s.links]) for s in n.inputs if hasattr(s,'default_value')]} for n in bpy.data.materials[name].node_tree.nodes if n.type in ('MIX_RGB','VALTORGB','TEX_IMAGE') or 'R8' in n.name or 'R15' in n.name]
(H/'material_probe.json').write_text(json.dumps(materials,indent=2))
print('## metal material probe complete',flush=True)
