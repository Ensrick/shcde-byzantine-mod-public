"""Modest source-shader darkening of existing team regions, no paint/texture edits."""
import bpy
GAIN=.80
NODE='R134_TeamRegionBrightness'
def apply():
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 materials={m for o in meshes for m in o.data.materials if m and m.get('team_colour')}
 assert materials,'No actual team materials selected'
 replacements={};records=[]
 for original in materials:
  assert NODE not in original.node_tree.nodes,'Refuse to apply brightness twice'
  mat=original.copy();mat.name=original.name+'_R134';nt=mat.node_tree
  bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
  field=bs.inputs['Base Color'].links[0].from_socket
  mul=nt.nodes.new('ShaderNodeMixRGB');mul.name=NODE;mul.blend_type='MULTIPLY';mul.inputs[2].default_value=(GAIN,GAIN,GAIN,1)
  nt.links.new(field,mul.inputs[1])
  mask=mat.get('team_mask_node')
  if mask:nt.links.new(nt.nodes[mask].outputs[0],mul.inputs[0])
  else:mul.inputs[0].default_value=1
  nt.links.new(mul.outputs[0],bs.inputs['Base Color'])
  assert bs.inputs['Base Color'].links[0].from_node==mul
  assert float(mat.get('team_mask_strength',.94))==float(original.get('team_mask_strength',.94))
  for socket in ['Normal','Roughness','Metallic']:
   a=original.node_tree.nodes[bs.name].inputs[socket];b=bs.inputs[socket]
   assert list(a.default_value) == list(b.default_value) if socket=='Normal' else a.default_value==b.default_value
   assert [(x.from_node.name,x.from_socket.name) for x in a.links]==[(x.from_node.name,x.from_socket.name) for x in b.links]
  replacements[original]=mat
  records.append({'original':original.name,'candidate':mat.name,'linear_gain':GAIN,'region':mask or 'whole team material','mask_strength':float(mat.get('team_mask_strength',.94))})
 seen=set()
 for ob in meshes:
  if ob.data in seen:continue
  seen.add(ob.data)
  for i,mat in enumerate(ob.data.materials):
   if mat in replacements:ob.data.materials[i]=replacements[mat]
 return records
