"""Shield mask adapter: retain a keyed paint material's transparent areas.

Use this TeamMask in an isolated shield atlas job. The shared identity renderer
replaces entire materials with opaque emission, which would turn a Chi-Rho's
transparent board-sized decal into an all-black team mask. This adapter changes
opaque BSDFs to emission while keeping the existing transparent shader branch.
No shared renderer or runtime file is changed by importing this module.
"""
import bpy

def emission(name,rgba):
 mat=bpy.data.materials.get(name) or bpy.data.materials.new(name);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
 em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=rgba;em.inputs['Strength'].default_value=1
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs['Emission'],out.inputs['Surface'])
 return mat

class TeamMask:
 def __init__(self):
  self.red=emission('Shield_Mask_Team',(1,0,0,1))
  self.black=emission('Shield_Mask_Other',(0,0,0,1))
  self.slots={};self.added=[];self.alpha={};self.overrides={self.red,self.black}

 def alpha_material(self,source):
  if source in self.alpha:return self.alpha[source]
  mat=source.copy();mat.name='Shield_Mask_Alpha_'+source.name;nt=mat.node_tree
  assert any(n.type=='BSDF_TRANSPARENT' for n in nt.nodes),'Alpha-preserving material has no transparent branch'
  opaque=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'];assert opaque
  emission=nt.nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(1,0,0,1) if source.get('team_colour') else (0,0,0,1)
  emission.inputs['Strength'].default_value=1
  for node in opaque:
   destinations=[l.to_socket for l in nt.links if l.from_socket==node.outputs['BSDF']]
   for socket in destinations:nt.links.new(emission.outputs['Emission'],socket)
  self.alpha[source]=mat;self.overrides.add(mat)
  return mat

 def apply(self,objects):
  for ob in objects:
   if not len(ob.material_slots):ob.data.materials.append(self.black);self.added.append(ob.data);continue
   for i,slot in enumerate(ob.material_slots):
    source=slot.material
    if source in self.overrides:continue
    self.slots[(ob.name,i)]=(ob,i,source)
    slot.material=self.alpha_material(source) if source and source.get('team_mask_preserve_alpha') else self.red if source and source.get('team_colour') else self.black

 def restore(self):
  for ob,i,mat in self.slots.values():
   if i<len(ob.material_slots) and ob.material_slots[i].material in self.overrides:ob.material_slots[i].material=mat
  for data in self.added:
   if len(data.materials) and data.materials[-1]==self.black:data.materials.pop(index=len(data.materials)-1)
  self.slots={};self.added=[]
