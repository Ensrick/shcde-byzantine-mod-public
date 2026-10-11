"""Independent saved-shader inspection, read-only native, no source mutations."""
import bpy,json,hashlib,sys
from pathlib import Path
out=Path(__file__).parent
root=out.parent
plan=json.loads(Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/purple_r33/PLAN.json').read_text())
build=json.loads((root/'candidate/build.json').read_text())
native=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(native)==build['candidate_sha256']
def val(x):
 if isinstance(x,(bool,str,int,float)) or x is None:return x
 try:return list(x)
 except:return str(x)
def node(n):
 fields={p:val(getattr(n,p)) for p in ['operation','blend_type','data_type','factor_mode','clamp_factor','clamp_result','layer_name','attribute_name','noise_dimensions','normalize','space','uv_map','interpolation','projection','extension','is_active_output'] if hasattr(n,p)}
 return dict(type=n.bl_idname,fields=fields,image=getattr(getattr(n,'image',None),'name',None),inputs=[dict(name=s.name,identifier=s.identifier,value=val(s.default_value)) for s in n.inputs if hasattr(s,'default_value')])
def links(m):return set((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links)
def props(m):return {k:val(m[k]) for k in m.keys()}
purple=plan['linear_purple'];clones=[('MI_Peasant','Lord_R33_Purple_Trousers'),('Lord_R30_Proximal_Shoulder_Leather','Lord_R33_Purple_Arm_Cloth')]
for source_name,clone_name in clones:
 source=bpy.data.materials[source_name];clone=bpy.data.materials[clone_name]
 assert props(source)==props(clone)
 assert not clone.get('team_colour') and not clone.get('lord_team_colour')
 assert not clone.animation_data and not clone.node_tree.animation_data
 assert clone.use_nodes==source.use_nodes
 assert tuple(clone.diffuse_color)==tuple(bpy.data.materials['Lord_R33_Purple_Arm_Cloth'].diffuse_color)
 for n in source.node_tree.nodes:
  a=node(n);b=node(clone.node_tree.nodes[n.name])
  if clone_name.endswith('Arm_Cloth') and n.name=='Principled BSDF':
   for x in b['inputs']:
    if x['name']=='Base Color':
     assert all(abs(c-v)<1e-7 for c,v in zip(x['value'],purple));x['value']=next(x['value'] for x in a['inputs'] if x['name']=='Base Color')
  assert a==b,(clone_name,n.name,'Original node changed')
 source_images=[n.image for n in source.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage']
 clone_images=[clone.node_tree.nodes[n.name].image for n in source.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage']
 assert source_images==clone_images
 b=clone.node_tree.nodes['Principled BSDF'];assert not b.inputs['Alpha'].is_linked and b.inputs['Alpha'].default_value==1
 source_links=links(source);clone_links=links(clone)
 if clone_name.endswith('Arm_Cloth'):
  assert source_links==clone_links and len(clone.node_tree.nodes)==len(source.node_tree.nodes)
 else:
  removed={('Mix','Result','Principled BSDF','Base Color')}
  added={
   ('Mix','Result','R33 original cloth luminance','Color'),
   ('R33 original cloth luminance','Val','R33 luminance plus reference','Value'),
   ('R33 original cloth luminance','Val','R33 softly bounded cloth texture','Value'),
   ('R33 luminance plus reference','Value','R33 softly bounded cloth texture','Value'),
   ('R33 softly bounded cloth texture','Value','R33 texture amplitude','Value'),
   ('R33 texture amplitude','Value','R33 texture floor','Value'),
   ('R33 texture floor','Value','R33 purple fabric','Color2'),
   ('R33 purple fabric','Color','Principled BSDF','Base Color')}
  assert clone_links==(source_links-removed)|added,('Incorrect shader connections',clone_links^((source_links-removed)|added))
  nt=clone.node_tree
  assert len(nt.nodes)==len(source.node_tree.nodes)+6
  assert nt.nodes['R33 original cloth luminance'].bl_idname=='ShaderNodeRGBToBW'
  for n,operation in [('R33 luminance plus reference','ADD'),('R33 softly bounded cloth texture','DIVIDE'),('R33 texture amplitude','MULTIPLY'),('R33 texture floor','ADD')]:assert nt.nodes[n].operation==operation
  assert abs(nt.nodes['R33 luminance plus reference'].inputs[1].default_value-plan['pants_luminance_reference'])<1e-9
  assert abs(nt.nodes['R33 texture amplitude'].inputs[1].default_value-plan['pants_luminance_remap']['amplitude'])<1e-7
  assert abs(nt.nodes['R33 texture floor'].inputs[1].default_value-plan['pants_luminance_remap']['floor'])<1e-7
  tint=nt.nodes['R33 purple fabric'];assert tint.blend_type=='MULTIPLY' and tint.inputs[0].default_value==1
  assert all(abs(a-b)<1e-7 for a,b in zip(tint.inputs[1].default_value,purple))
  assert nt.nodes['R33 softly bounded cloth texture'].inputs[0].links[0].from_node==nt.nodes['R33 original cloth luminance']
  assert nt.nodes['R33 softly bounded cloth texture'].inputs[1].links[0].from_node==nt.nodes['R33 luminance plus reference']
for name,r in plan['objects'].items():
 ob=bpy.data.objects[name];assert len(ob.material_slots)==1
 assert ob.material_slots[0].link=='OBJECT' and ob.material_slots[0].material.name==r['purple_material']
 assert ob.data.materials[0].name==r['source_slots'][0]['material']
 assert len(ob.data.vertices)==r['vertices'] and len(ob.data.polygons)==r['faces']
 assert all(p.material_index==0 for p in ob.data.polygons)
assert bpy.data.objects['R10 active collision Male_Peasant_Legs'].data==bpy.data.objects['Male_Peasant_Legs'].data
assert bpy.data.objects['R10 active collision Male_Peasant_Legs'].data.materials[0].name=='MI_Peasant'
assert bpy.data.objects['Lord_R30_Original_Closed_Hands'].material_slots[1].material.name=='Varangian_Armour_Glove'
report=dict(status='PASS independent saved native shader/slot review',candidate=str(native),candidate_sha256=sha(native),source_sha256=plan['source_sha256'],slot_scope=list(plan['objects']),original_private_copy_nodes='EXACT except declared Arm_Cloth Base Color and both diffuse-color previews',image_datablocks='ORIGINAL pointers retained for every original image node',pants_remap='EXACT declared six-node bounded luminance remap, correct denominator order, original ORM/normal graph preserved',pants_shared_data='UNCHANGED shared MI_Peasant with hidden collision copy',original_hands='UNCHANGED glove assignment',alpha='ONE unlinked on both new private materials',team_flags='ABSENT on both private copies',drivers='ABSENT on both private material/node trees',native_saves=0,limits='This independent review checks saved shader graph/slot implementation. Parent source-first state and complete-motion check protects original asset. Visual and author review remain separate.')
(out/'SAVED_SHADER_REVIEW.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
