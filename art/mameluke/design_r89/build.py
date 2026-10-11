"""Ten material sets on the unchanged, directly fitted Cataphract scale suit."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import guard as g,common as c,palettes as p
I=json.loads((H/'intake.json').read_text());assert g.sha(I['source_scene'])==I['source_sha256']
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
geometry={o.name:g.geo(o) for o in s.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in s.objects};rigs={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
actions=g.actions();original_materials={m.name:c.material_hash(m) for m in bpy.data.materials}
unshaded=[m.name for m in bpy.data.materials if m.node_tree is None]
assert unshaded
try:g.material(bpy.data.materials[unshaded[0]])
except AttributeError:failed_guard_red=True
else:raise AssertionError('Historical null-node failure no longer reproduced')
assert c.material_hash(bpy.data.materials[unshaded[0]])==original_materials[unshaded[0]]
scale_objects=['Mameluke_R88_Cataphract_R83_Full_Original_Torso','Mameluke_R88_Cataphract_R83_Full_Original_boots',
 'Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor',
 'Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Mameluke_R56_Saddle_Rear_Coverage_Underlap']
helmet='Mameluke_Lower_Helmet_R14';shield='Mameluke_Seljuk_Eagle_Shield_R28'
target_materials={bpy.data.objects[n].material_slots[0].material.name:'scale' for n in scale_objects}
target_materials[bpy.data.objects[helmet].material_slots[0].material.name]='helmet'
target_materials[bpy.data.objects[shield].material_slots[0].material.name]='shield'
for o in s.objects:
 if o.type not in ('MESH','CURVE') or o.hide_render:continue
 for sl in o.material_slots:
  m=sl.material
  if m and m.use_nodes and ('Source armor edging grain into gold R15' in m.node_tree.nodes or 'Exact armor trim palette R41' in m.node_tree.nodes):
   target_materials[m.name]='kit_trim'
bindings=[dict(object=o.name,slot=i,source=sl.material.name) for o in s.objects if o.type in ('MESH','CURVE') and not o.hide_render
 for i,sl in enumerate(o.material_slots) if sl.material and sl.material.name in target_materials]
assert len(bindings)>=16
curve_bindings=[z for z in bindings if bpy.data.objects[z['object']].type=='CURVE']
assert curve_bindings and all(not states[z['object']]['materials'] for z in curve_bindings)

def node(m,typ,label):
 n=m.node_tree.nodes.new(typ);n.name='R89 '+label;n.label=n.name;return n
def math(m,op,a,b):
 n=node(m,'ShaderNodeMath',op);n.operation=op
 for sl,v in zip(n.inputs,(a,b)):
  if isinstance(v,(int,float)):sl.default_value=v
  else:m.node_tree.links.new(v,sl)
 return n.outputs[0]
def ramp(m,source,low,high,label):
 nt=m.node_tree;bw=node(m,'ShaderNodeRGBToBW',label+' original wear');nt.links.new(source,bw.inputs[0])
 level=node(m,'ShaderNodeMapRange',label+' wear range');level.clamp=True
 for k,v in [('From Min',0),('From Max',.5),('To Min',0),('To Max',1)]:level.inputs[k].default_value=v
 nt.links.new(bw.outputs[0],level.inputs['Value'])
 mix=node(m,'ShaderNodeMixRGB',label+' palette');mix.inputs[1].default_value=(*low,1);mix.inputs[2].default_value=(*high,1)
 nt.links.new(level.outputs[0],mix.inputs[0]);return mix.outputs[0]
registry={}
for finish,fp in p.FINISHES.items():
 for trim,tp in p.TRIMS.items():
  key=finish+'_'+trim;mapping={};sigs={}
  for oldname,role in target_materials.items():
   old=bpy.data.materials[oldname];old.use_fake_user=True;m=old.copy();m.name='Mameluke_R89_'+key+'_'+role+'_'+str(len(mapping));m.use_fake_user=True
   nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
   if role=='scale':
    raw=nt.nodes['Image Texture'].outputs['Color'];metal=nt.nodes['Image Texture.001'].outputs['Color']
    colored=ramp(m,raw,fp['low'],fp['high'],'Metal')
    mix=nt.nodes['R88_Metal_Only_Original_Leather'];nt.links.new(colored,mix.inputs[2])
    # Classify only original warm metallic ornament texels, BEFORE the new plate
    # palette. Red/brassy plate tint cannot accidentally become silver trim.
    sep=node(m,'ShaderNodeSeparateColor','Original ornament color');sep.mode='RGB';nt.links.new(raw,sep.inputs[0])
    r,gr,b=sep.outputs['Red'],sep.outputs['Green'],sep.outputs['Blue']
    warm=math(m,'MULTIPLY',math(m,'GREATER_THAN',r,.075),math(m,'LESS_THAN',b,math(m,'MULTIPLY',r,.75)))
    warm=math(m,'MULTIPLY',warm,math(m,'GREATER_THAN',gr,math(m,'MULTIPLY',r,.30)))
    mask=math(m,'MULTIPLY',warm,math(m,'GREATER_THAN',metal,.45))
    decorated=node(m,'ShaderNodeMixRGB','Original metallic ornaments only');nt.links.new(mask,decorated.inputs[0]);nt.links.new(mix.outputs[0],decorated.inputs[1])
    nt.links.new(ramp(m,raw,tp[0][:3],tp[1][:3],'Trim'),decorated.inputs[2]);nt.links.new(decorated.outputs[0],bs.inputs['Base Color'])
   elif role=='helmet':
    nt.nodes['Matching helmet steel R33'].inputs[2].default_value=(*fp['mid'],1)
    original=nt.nodes['Image Texture.002'].outputs['Color'];orn=nt.nodes['Original gold only on retained decorations R33']
    nt.links.new(ramp(m,original,tp[0][:3],tp[1][:3],'Crown trim'),orn.inputs[2])
   elif role=='shield':
    raw=nt.nodes['Image Texture'].outputs['Color'];mix=nt.nodes['Gild only six original eagles R33']
    nt.links.new(ramp(m,raw,fp['low'],fp['high'],'Shield field'),mix.inputs[1])
    nt.nodes['Weathered gold eagle relief R33'].inputs[2].default_value=(.42,.225,.055,1) if trim=='gold' else (.50,.54,.60,1)
   else:
    n=nt.nodes.get('Source armor edging grain into gold R15') or nt.nodes.get('Exact armor trim palette R41');assert n
    n.inputs[1].default_value=tp[0];n.inputs[2].default_value=tp[1]
   mapping[oldname]=m.name;sigs[m.name]=g.material(m)
  rows=[dict(object=z['object'],slot=z['slot'],material=mapping[z['source']],source=z['source']) for z in bindings]
  registry[key]=dict(finish=finish,trim=trim,palette=fp,trim_palette=tp,bindings=rows,material_signatures=sigs)
  print('## R89 built palette',key,flush=True)

def verify(key,deep=True):
 assert {n:g.geo(bpy.data.objects[n]) for n in geometry}==geometry
 assert {n:c.rig_hash(bpy.data.objects[n]) for n in rigs}==rigs
 assert g.actions()==actions
 if deep:assert {n:c.material_hash(bpy.data.materials[n]) for n in original_materials}==original_materials
 changed={z['object'] for z in bindings}
 for n,state in states.items():
  expected=json.loads(json.dumps(state));actual=json.loads(json.dumps(c.state(bpy.data.objects[n])))
  if n in changed and bpy.data.objects[n].type=='MESH':
   for z in registry[key]['bindings']:
    if z['object']==n:expected['materials'][z['slot']]=['OBJECT',z['material']]
  assert expected==actual,('Object state changed',n)
 for z in registry[key]['bindings']:
  sl=bpy.data.objects[z['object']].material_slots[z['slot']]
  assert sl.link=='OBJECT' and sl.material.name==z['material']
 if deep:
  for entry in registry.values():
   assert all(g.material(bpy.data.materials[n])==v for n,v in entry['material_signatures'].items())
 return dict(meshes_exact=len(geometry),original_materials_exact=len(original_materials),rigs_exact=len(rigs),actions_exact=len(actions),all_object_states_scoped=True)
p.apply(registry,p.DEFAULT);checks=verify(p.DEFAULT)
s['Mameluke_R89_registry']=json.dumps(registry)
O=Path(I['output']);O.mkdir(parents=True,exist_ok=True);dest=O/'Mameluke_R89_Scale_Mail_Five_Finishes_Two_Trims.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));checks=verify(p.DEFAULT)
for key in registry:p.apply(registry,key);verify(key,deep=False)
p.apply(registry,p.DEFAULT)
assert g.sha(I['source_scene'])==I['source_sha256']
receipt=dict(scene=str(dest),scene_sha256=g.sha(dest),source_scene=I['source_scene'],source_sha256=I['source_sha256'],registry=registry,default=p.DEFAULT,
 geometry=geometry,rigs=rigs,actions=actions,checks=checks,variant_sets_checked_after_reopen=len(registry),
 null_node_guard_regression=dict(original_guard_RED=failed_guard_red,complete_original_material_guard_GREEN=True,unshaded_materials=unshaded),
 curve_slot_guard=dict(mesh_only_state_omits_curve_slots_RED=True,explicit_all_mesh_curve_slot_checks_GREEN=True,curve_bindings=curve_bindings),
 scope='Static material library; ten appearance bindings saved. Geometry/rig/pose/grips untouched. Neck/shoulder fitting remains pending inspection.',author_review='pending',installed=False)
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2));print('## R89 saved and reopened ten palette sets',flush=True)
