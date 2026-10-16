"""Native palette/team/solid-coat selection; never paint rendered pixels."""
from pathlib import Path
import json,hashlib,importlib.util,colorsys
import bpy
H=Path(__file__).parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
FIXED={'CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Mameluke_CC0_Black_Beard_R11','Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001'}
def canonical(name):return name.removeprefix('Mameluke_R102_Lamellar_')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def palette(style,finish,trim):
 manifest=json.loads((H/'palettes.json').read_text());assert sha(manifest['library'])==manifest['sha256'];row=next(r for r in manifest['palettes'] if (r['style'],r['finish'],r['trim'])==(style,finish,trim));visible=[o for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render];targets={canonical(o.name):o for o in visible};selected=[b for b in row['bindings'] if b['object'] in targets and b['object'] not in FIXED];names=tuple(dict.fromkeys(b['material'] for b in selected))
 with bpy.data.libraries.load(manifest['library'],link=False) as (_,dst):dst.materials=list(names)
 materials={name:m for name,m in zip(names,dst.materials)};assert all(materials.values());resolved=[]
 for name,m in materials.items():
  for ref in row['coordinate_frames'][name]:
   tree=m.node_tree
   for part in ref['path'][:-1]:tree=tree.nodes[part].node_tree
   node=tree.nodes[ref['path'][-1]];ob=targets.get(canonical(ref['object']))
   if ob is None:
    ob=bpy.data.objects.get(ref['object']);assert ob and ob.type=='EMPTY',('Unresolved approved coordinate frame',ref)
   node.object=ob;resolved.append({'material':m.name,'path':ref['path'],'object':ob.name})
 applied=[]
 for binding in selected:
  ob=targets[binding['object']];index=binding['slot'];assert index<len(ob.material_slots),(ob.name,index);ob.material_slots[index].link='OBJECT';ob.material_slots[index].material=materials[binding['material']];applied.append({'object':ob.name,'slot':index,'material':ob.material_slots[index].material.name})
 required=['Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Sabre_Roll_Corrected_R10','Mameluke_R38_Matching_Sabre_Scabbard','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor'];assert all(any(a['object']==targets[k].name for a in applied) for k in required)
 return {'style':style,'finish':finish,'trim':trim,'applied':applied,'coordinate_frames':resolved,'library_sha256':manifest['sha256']}
def team(name):
 colors=json.loads((R/'art/cataphract/review/variant_palette_r113/palette_checks.json').read_text())['palette'];labels={k.lower().replace(' ','_'):k for k in colors};assert name in labels;target=colors[labels[name]];red=colors['Red'];ht,st,vt=colorsys.rgb_to_hsv(*target);_,sr,vr=colorsys.rgb_to_hsv(*red);changed=[];seen=set()
 def tint(value):
  original=tuple(value)
  if name=='red':return original
  _,sat,v=colorsys.rgb_to_hsv(*original[:3]);rgb=colorsys.hsv_to_rgb(ht,min(1,sat*st/sr),v*(vt/vr)*(.43 if name=='black' else 1));return rgb+original[3:]
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
  for i,slot in enumerate(ob.material_slots):
   source=slot.material
   if not source or not source.get('team_colour',source.get('team_color_region',False)) or source in seen:continue
   seen.add(source);m=source.copy();m.name='R118_Team_'+name+'_'+source.name;nt=m.node_tree;node=nt.nodes.get(source.get('team_colour_tint_node','')) or nt.nodes.get('SHCDE_Team_Color')
   if node and node.type=='RGB':before=list(node.outputs[0].default_value);node.outputs[0].default_value=tint(before);branch=node.name
   elif 'Varangian_Padded_Team' in source.name:
    node=nt.nodes.get('Vector Math');assert node and node.operation=='MULTIPLY' and not node.inputs[1].is_linked;before=list(node.inputs[1].default_value);node.inputs[1].default_value=tint(before);branch=node.name+'.input1'
   else:raise RuntimeError('No explicit team branch: '+source.name)
   for other in bpy.context.scene.objects:
    if other.type not in ['MESH','CURVE'] or other.hide_render:continue
    for linked in other.material_slots:
     if linked.material==source:linked.link='OBJECT';linked.material=m
   changed.append({'source':source.name,'material':m.name,'branch':branch,'original':before,'team':name})
 assert len(changed)>=3,('Missing actual team regions',len(changed));return changed
def coat(name):
 parameters={'white':((.735,.745,.75),(.14,.145,.15)), 'chestnut':((.42,.215,.105),(.22,.11,.055)), 'dark_brown':((.235,.135,.085),(.08,.065,.05)), 'black':((.065,.068,.074),(.035,.038,.043)), 'grey':((.47,.49,.51),(.14,.15,.16))};assert name in parameters
 path=R/'art/horse/kenchoo_coats/six_coats_r49/material_coats.py';spec=importlib.util.spec_from_file_location('r118_native_solid_coats',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];baseline=body.material_slots[0].material;key='MamelukeSolid_'+name;module.COATS=module.COATS+(key,);module.PARAMETERS[key]={'body_srgb':parameters[name][0],'hair_srgb':parameters[name][1],'texture_power':.50};report=module.apply_coat(body,key,baseline)
 material=body.data.materials[0];body.material_slots[0].link='OBJECT';body.material_slots[0].material=material
 # The shared White-coat recipe intentionally preserves the original pink/white
 # muzzle. Solid Mameluke coats instead use a dark, textured muzzle; retain the
 # original normals/roughness and anatomical mask, without carrying a white blaze.
 nt=material.node_tree;tex=nt.nodes['Image Texture'];body_mix=next(n for n in nt.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX' and n.inputs[1].is_linked and n.inputs[1].links[0].from_node==tex and n.inputs[2].is_linked)
 # Retain texture luminance, not the donor's black points/white markings. Hair,
 # muzzle and hooves have their own semantic masks later in the shader.
 for link in list(body_mix.inputs[0].links):nt.links.remove(link)
 body_mix.inputs[0].default_value=1
 muzzle={'white':(.15,.15,.155),'chestnut':(.12,.075,.05),'dark_brown':(.075,.055,.04),'black':(.045,.048,.053),'grey':(.105,.11,.12)}[name];skin=next(n for n in nt.nodes if n.type=='ATTRIBUTE' and n.attribute_name=='R49_Horse_MuzzleZone');mix=next(link.to_node for link in skin.outputs['Fac'].links if link.to_node.type=='MIX_RGB');texture=next(n for n in nt.nodes if n.type=='RGBTOBW').outputs[0];detail=module.math(nt,'POWER',module.math(nt,'DIVIDE',texture,.066),.3);detail=module.math(nt,'MINIMUM',module.math(nt,'MAXIMUM',detail,.6),1.3);tinted=module.mix(nt,module.linear(muzzle),detail,mode='MULTIPLY');nt.links.new(tinted,mix.inputs[2]);assert body.material_slots[0].material==material
 report.update(requested_solid_coat=name,source_recipe_sha256=sha(path),actual_material=material.name,actual_slot_link=body.material_slots[0].link,muzzle_srgb=muzzle,donor_black_points_and_white_markings_removed=True);return report
