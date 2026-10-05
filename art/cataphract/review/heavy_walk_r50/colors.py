"""Deep red through actual 3D team shader branches; fixed motif ink untouched."""
import bpy
RED=(.24,.003,.0015)
BLUE=(.003,.024,.24)
def apply(team='red'):
 rgb=RED if team=='red' else BLUE
 changed=[]
 for m in bpy.data.materials:
  users=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(s.material==m for s in o.material_slots)]
  if not users:continue
  nt=m.node_tree if m.use_nodes else None
  if m.name=='Cataphract_Cloak_Team':
   nt.nodes['R36_Team_Depth'].inputs[0].default_value=rgb
   m.diffuse_color=(*tuple(.56*v for v in rgb),1);changed.append(m.name)
  elif m.name=='Cataphract_Plume_Team':
   m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
   bs.inputs['Base Color'].default_value=(*tuple(.56*v for v in rgb),1)
   bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.87
   bs.inputs['Specular IOR Level'].default_value=.22
   m.diffuse_color=(*tuple(.56*v for v in rgb),1);changed.append(m.name)
  elif m.name=='Varangian_Padded_Team':
   nt.nodes['Vector Math'].inputs[1].default_value=(.65,.025,.015) if team=='red' else (.015,.08,.65)
   changed.append(m.name)
  elif nt and nt.nodes.get('R6_Team_Tint'):
   nt.nodes['R6_Team_Tint'].outputs[0].default_value=(*rgb,1);changed.append(m.name)
  elif nt and nt.nodes.get('R10_Team_Tint'):
   nt.nodes['R10_Team_Tint'].outputs[0].default_value=(*rgb,1);changed.append(m.name)
  elif nt and nt.nodes.get('SHCDE_Team_Color'):
   nt.nodes['SHCDE_Team_Color'].outputs[0].default_value=(*tuple(.75*v for v in rgb),1);changed.append(m.name)
 return {'team':team,'cloth_red_linear':RED,'cloth_blue_linear':BLUE,'changed_materials':changed,'scope':'Only team-color shader branches. Original cloth/paint texture, fixed motif colors, UVs, metal and horse coat retained.'}
