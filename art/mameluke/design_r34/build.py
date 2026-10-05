"""Separate silver metal ornament variants of both approved R33 finishes."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r34');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r33/manifest.json').read_text())
def new(mat,kind,name):
 n=mat.node_tree.nodes.new(kind);n.name=name+' R34';n.label=n.name;return n
def mathnode(mat,op,a,b):
 n=new(mat,'ShaderNodeMath',op);n.operation=op
 for s,x in zip(n.inputs,(a,b)):
  if isinstance(x,(float,int)):s.default_value=x
  else:mat.node_tree.links.new(x,s)
 return n.outputs[0]
def silver_color(mat,source,label):
 nt=mat.node_tree;bw=new(mat,'ShaderNodeRGBToBW',label+' original wear');nt.links.new(source,bw.inputs[0]);value=new(mat,'ShaderNodeMapRange',label+' silver luminance');value.clamp=True
 for k,v in [('From Min',0),('From Max',.45),('To Min',.22),('To Max',.62)]:value.inputs[k].default_value=v
 nt.links.new(bw.outputs[0],value.inputs['Value']);mul=new(mat,'ShaderNodeMixRGB',label+' silver');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(.90,.95,1,1);nt.links.new(value.outputs[0],mul.inputs[1]);return mul.outputs[0]
def replace_gold_metal(mat):
 # Select final warm gold albedo only on metal: protects warm dark steel,
 # nonmetal glove/boot/sword grip leather, and separate cloth BSDF branches.
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');source=bs.inputs['Base Color'].links[0].from_socket
 rgb=new(mat,'ShaderNodeSeparateColor','Final original gold metal channels');rgb.mode='RGB';nt.links.new(source,rgb.inputs[0]);r=rgb.outputs['Red'];b=rgb.outputs['Blue']
 bright=mathnode(mat,'GREATER_THAN',r,.075);warm=mathnode(mat,'LESS_THAN',b,mathnode(mat,'MULTIPLY',r,.75));mask=mathnode(mat,'MULTIPLY',bright,warm)
 metal=bs.inputs['Metallic'].links[0].from_socket if bs.inputs['Metallic'].is_linked else bs.inputs['Metallic'].default_value;mask=mathnode(mat,'MULTIPLY',mask,mathnode(mat,'GREATER_THAN',metal,.45))
 mix=new(mat,'ShaderNodeMixRGB','Original gold metal becomes silver');nt.links.new(mask,mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(silver_color(mat,source,'Existing metal decoration'),mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
variants=[]
for v in base['variants']:
 src=Path(v['candidate']);assert sha(src)==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;finish=v['finish'];changes=[]
 objects=['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_R10_Hind_Leather_Hem','Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Sabre_Roll_Corrected_R10']
 for name in objects:
  old=bpy.data.objects[name].material_slots[0].material;old.use_fake_user=True;mat=old.copy();mat.name=f'R34_{finish}_Silver_'+old.name;bindings=[]
  for ob in bpy.context.scene.objects:
   if ob.type!='MESH' or ob.hide_render:continue
   for i,s in enumerate(ob.material_slots):
    if s.material==old:s.link='OBJECT';s.material=mat;bindings.append([ob.name,i])
  assert bindings;nt=mat.node_tree;changes.append({'original_material':old.name,'candidate_material':mat.name,'bindings':bindings,'changed_inputs':[]})
  if name=='Cataphract_R10_Hind_Leather_Hem':
   n=nt.nodes['Source armor edging grain into gold R15'];n.inputs[1].default_value=(.18,.195,.215,1);n.inputs[2].default_value=(.55,.59,.64,1);changes[-1]['changed_inputs']=[[n.name,1],[n.name,2]]
  elif name=='Mameluke_Lower_Helmet_R14':
   source=nt.nodes['Image Texture.002'].outputs['Color'];mix=nt.nodes['Original gold only on retained decorations R33'];nt.links.new(silver_color(mat,source,'Retained crown decoration'),mix.inputs[2])
  elif name=='Mameluke_Seljuk_Eagle_Shield_R28':
   n=nt.nodes['Weathered gold eagle relief R33'];n.inputs[2].default_value=(.50,.54,.60,1);changes[-1]['changed_inputs']=[[n.name,2]]
  else:replace_gold_metal(mat)
 dest=D/f'Mameluke_{finish}_Silver_Trim_R34.blend';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({'finish':finish,'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'changes':changes})
m={'variants':variants,'review_directory':str(D/'review'),'scope':'Separate silver ornament copies of both R33 finishes. Body armor bindings/studs, limb bindings/studs, horse armor edging, retained helmet gold rays/tip/decorations, shield eagles and sabre gold metal become silver. Existing warm versus blue-grey steel, crown alternation, shield region masks, cloth/yellow embroidery, hands/pose/mesh/UV/skin/normals, all packed maps and physical roughness/metallic remain unchanged. No game export.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R34 two silver finish scenes saved',flush=True)
