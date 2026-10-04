"""Source-relative material, belt and sash corrections; no pose edits here."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
def mathnode(nt,op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,x in enumerate((a,b)):
  if isinstance(x,(float,int)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
def leather_finish(material):
 """Same brown pigment/softer sheen, preserving original normal and texture values."""
 mat=material.copy();mat.name='Mameluke_Leather_'+material.name;nt=mat.node_tree
 bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 old=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
 if old is None:
  rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=bs.inputs['Base Color'].default_value;old=rgb.outputs[0]
 bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(old,bw.inputs[0]);remap=nt.nodes.new('ShaderNodeMapRange');remap.clamp=True
 nt.links.new(bw.outputs[0],remap.inputs['Value']);remap.inputs['From Min'].default_value=.02;remap.inputs['From Max'].default_value=.60
 color=nt.nodes.new('ShaderNodeMixRGB');color.inputs[1].default_value=(.012,.0035,.0012,1);color.inputs[2].default_value=(.10,.031,.0085,1)
 nt.links.new(remap.outputs[0],color.inputs[0]);nt.links.new(color.outputs[0],bs.inputs['Base Color'])
 for name,val in [('Metallic',0),('Roughness',.42),('Coat Weight',.08),('Coat Roughness',.36)]:
  for link in list(bs.inputs[name].links):nt.links.remove(link)
  bs.inputs[name].default_value=val
 return mat
def apply():
 original=bpy.data.objects['Mameluke_Original_Lamellar_Leather_R3'];armor=original.copy();armor.data=original.data.copy();armor.name='Mameluke_Lamellar_Leather_No_Shoulder_Belt_R4'
 bpy.context.scene.collection.objects.link(armor);armor.hide_render=False;armor.hide_set(False);original.hide_render=True;original.hide_set(True)
 mat=original.data.materials[0].copy();mat.name='Mameluke_Softer_Leather_Original_Lamellar_R4';armor.data.materials[0]=mat
 nt=mat.node_tree
 # Scoped R3 constants: only the leather field, not original straps/padding.
 for n in nt.nodes:
  if n.type=='MATH' and n.operation=='ADD' and not n.inputs[0].is_linked and abs(n.inputs[0].default_value-.26)<1e-5:n.inputs[0].default_value=.38
  if n.type=='MATH' and n.operation=='SUBTRACT' and not n.inputs[0].is_linked:
   if abs(n.inputs[0].default_value-.22)<1e-5:n.inputs[0].default_value=.08
   elif abs(n.inputs[0].default_value-.24)<1e-5:n.inputs[0].default_value=.36
 selection=json.loads((HERE/'selection.json').read_text());belt=set(selection['vertices']);assert len(belt)==419
 keep=armor.vertex_groups.new(name='Keep_Armor_Without_Shoulder_Belt_R4');keep.add([v.index for v in armor.data.vertices if v.index not in belt],1,'REPLACE')
 mask=armor.modifiers.new('Remove_Shoulder_Belt_And_Hardware_R4','MASK');mask.vertex_group=keep.name
 for name in ('Byzantine_Mail_Gorget','Byzantine_Mail_Front_Slit_Liner'):
  o=bpy.data.objects.get(name)
  if o:o.hide_render=True;o.hide_set(True)
 # Reuse the independently reviewed sash fitter; no duplicate rest-space ray.
 import sash_fit
 wrap,sash_report=sash_fit.apply(armor.name)
 # Matching finish only on plate-armor objects, retaining tack/team blanket.
 horse=[];cache={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or o.hide_render:continue
  if o.name in ('Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure'):
   for slot in o.material_slots:
    src=slot.material
    if src.name not in cache:cache[src.name]=leather_finish(src)
    slot.link='OBJECT';slot.material=cache[src.name]
   horse.append(o.name)
 return armor,{'belt_vertices':419,'belt_faces':selection['selected_faces'],'sash_fit':sash_report,'horse_plate_objects':horse}
