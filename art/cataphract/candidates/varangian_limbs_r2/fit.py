"""Matching Varangian limb meshes with original fist/rig preserved."""
import bpy,math,json,numpy as np,hashlib
from mathutils import Matrix,Vector

BG='Cataphract_Varangian_Bracers_Greaves_Boots_R2'
HANDS='Cataphract_Varangian_Gloved_Hands_R2'
HIDE=('Male_Peasant_Arms','Male_Peasant_Body','Male_Peasant_Legs','Male_Peasant_Feet')

def split_twist(ob,rig):
 lo=ob.vertex_groups.get('lowerarm_r')
 if not lo:return 0
 name='CAT_R1_ARM_R_Twist'
 assert ob.vertex_groups.get(name) is None,'Donor already carries new twist weights'
 target=ob.vertex_groups.new(name=name)
 e=rig.data.bones['lowerarm_r'].head_local;w=rig.data.bones['hand_r'].head_local
 f=(w-e).normalized();to_rig=rig.matrix_world.inverted()@ob.matrix_world
 selected=[(v.index,next((g.weight for g in v.groups if g.group==lo.index),0)) for v in ob.data.vertices]
 selected=[(i,a) for i,a in selected if a>1e-7]
 for i,a in selected:
  t=(to_rig@ob.data.vertices[i].co-e).dot(f)/(w-e).length
  t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t)
  lo.add([i],a*(1-t),'REPLACE')
  if t:target.add([i],a*t,'REPLACE')
 return len(selected)

def append_limbs(rig,donor):
 with bpy.data.libraries.load(str(donor),link=False) as (src,dst):
  assert all(n in src.objects for n in ('Varangian_Armour_BG','Male_Peasant_Arms'))
  dst.objects=['Varangian_Armour_BG','Male_Peasant_Arms']
 report=[]
 for ob,name in zip(dst.objects,(BG,HANDS)):
  bpy.context.scene.collection.objects.link(ob);donor_rig=ob.parent
  assert len(ob.vertex_groups)>4
  weighted=[g.name for g in ob.vertex_groups if g.name in rig.data.bones]
  drift={n:max(abs(a-b) for x,y in zip(donor_rig.data.bones[n].matrix_local,rig.data.bones[n].matrix_local) for a,b in zip(x,y)) for n in weighted}
  assert max(drift.values())<2e-6,drift
  if name==HANDS:
   old=bpy.data.objects['Male_Peasant_Arms']
   assert len(old.data.vertices)==len(ob.data.vertices)==3315
   assert max((a.co-b.co).length for a,b in zip(old.data.vertices,ob.data.vertices))<1e-7,'Donor hand shape changed'
  ob.name=name;ob.animation_data_clear();ob.parent=rig
  ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
  for mod in list(ob.modifiers):
   if mod.type in ('ARMATURE','COLLISION'):ob.modifiers.remove(mod)
  arm=ob.modifiers.new('Cataphract_native_shared_rig_R2','ARMATURE');arm.object=rig
  ob.hide_render=ob.hide_viewport=False
  bpy.context.view_layer.update();selected=split_twist(ob,rig)
  report.append({'object':name,'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),'weighted_bones':weighted,
   'rest_matrix_max_error':max(drift.values()),'twist_weight_vertices':selected,
   'materials':[s.material.name if s.material else None for s in ob.material_slots]})
 hidden={}
 for name in HIDE:
  ob=bpy.data.objects[name];hidden[name]=ob.hide_render;ob.hide_render=True
 rig['cataphract_rest_forearm_meshes']=json.dumps([BG,'Cataphract_Varangian_Torso_R1'])
 bpy.context.view_layer.update()
 return report,hidden

def steel_mace(mace):
 original=mace.material_slots[0].material
 steel=original.copy();steel.name='Cataphract_Ornate_Mace_Dark_Steel_R2'
 nt=steel.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 link=next(l for l in nt.links if l.to_node==bs and l.to_socket==bs.inputs['Base Color'])
 color=link.from_socket;nt.links.remove(link)
 bw=nt.nodes.new('ShaderNodeRGBToBW');bw.name='Retain worn albedo luminance'
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.name='Dark cool steel; original wear retained'
 ramp.color_ramp.elements[0].color=(.035,.043,.055,1)
 ramp.color_ramp.elements[1].color=(.24,.26,.285,1)
 nt.links.new(color,bw.inputs['Color']);nt.links.new(bw.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
 bs.inputs['Metallic'].default_value=.90;bs.inputs['Roughness'].default_value=.29
 steel['cataphract_finish']='dark steel';steel['gilded_original_material']=original.name
 original.use_fake_user=True;steel.use_fake_user=True
 mace.material_slots[0].link='OBJECT';mace.material_slots[0].material=steel
 mace['cataphract_steel_material']=steel.name;mace['cataphract_gilded_material']=original.name
 return {'steel_material':steel.name,'gilded_original_material':original.name,'metallic':.9,'roughness':.29,
  'preserved':'Original mace albedo luminance/wear, normal map, geometry, UVs and grip. Gold shader retained unchanged.'}

def select_mace_finish(mace,gilded=False):
 key='cataphract_gilded_material' if gilded else 'cataphract_steel_material'
 mace.material_slots[0].material=bpy.data.materials[mace[key]]
