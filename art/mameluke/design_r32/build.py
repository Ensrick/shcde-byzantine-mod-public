"""Optional blue-grey steel study from immutable R31; shaders only."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((H.parent/'design_r31/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0
changes=[]
def copy_material(oldname):
 old=bpy.data.materials[oldname];old.use_fake_user=True;mat=old.copy();mat.name='R32_BlueGrey_'+oldname
 bindings=[]
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH' or ob.hide_render:continue
  for i,slot in enumerate(ob.material_slots):
   if slot.material==old:
    slot.link='OBJECT';slot.material=mat;bindings.append([ob.name,i])
 assert bindings
 changes.append({'original':old.name,'candidate':mat.name,'bindings':bindings})
 return mat
def new(mat,kind,name):
 n=mat.node_tree.nodes.new(kind);n.name=name+' R32';n.label=n.name;return n
def cool_source(mat,source,low=.04,high=.45):
 nt=mat.node_tree;bw=new(mat,'ShaderNodeRGBToBW','Source metal relief luminance');nt.links.new(source,bw.inputs[0])
 value=new(mat,'ShaderNodeMapRange','Blue grey metal texture brightness');value.clamp=True
 for k,v in [('From Min',0),('From Max',.5),('To Min',low),('To Max',high)]:value.inputs[k].default_value=v
 nt.links.new(bw.outputs[0],value.inputs['Value'])
 tint=new(mat,'ShaderNodeMixRGB','Cool blue grey steel with original relief');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(.64,.80,1,1);nt.links.new(value.outputs[0],tint.inputs[1]);return tint.outputs[0]
def preserve_gold_mask(mat,source):
 # Gold is warmer in the original albedo; protect it by its red-blue ratio.
 nt=mat.node_tree;rgb=new(mat,'ShaderNodeSeparateColor','Original gold versus steel colors');rgb.mode='RGB';nt.links.new(source,rgb.inputs[0])
 ratio=new(mat,'ShaderNodeMath','Blue to red gold exclusion');ratio.operation='DIVIDE';nt.links.new(rgb.outputs['Blue'],ratio.inputs[0]);nt.links.new(rgb.outputs['Red'],ratio.inputs[1])
 mask=new(mat,'ShaderNodeMapRange','Preserve original warm gold details');mask.clamp=True
 for k,v in [('From Min',.42),('From Max',.78),('To Min',0),('To Max',1)]:mask.inputs[k].default_value=v
 nt.links.new(ratio.outputs[0],mask.inputs['Value']);return mask.outputs[0]
def tint_bsdf(mat,mask=None,low=.04,high=.45):
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');s=bs.inputs['Base Color'];assert s.is_linked;source=s.links[0].from_socket
 cool=cool_source(mat,source,low,high)
 if mask:
  mix=new(mat,'ShaderNodeMixRGB','Steel tint restricted to original metal');nt.links.new(mask,mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(cool,mix.inputs[2]);cool=mix.outputs[0]
 nt.links.new(cool,s)
# These palettes are already isolated from gold, fabric and leather.
for oldname,nodename in [('Mameluke_Darker_Ivory_Woven_Trousers_R31','Original_Plate_Detail_Helmet_Dark_Metal_R8'),
 ('Mameluke_Helmet_Metal_Cataphract_Varangian_Steel_Lamellae_R4_bo','Helmet_Nongold_Palette_R8'),
 ('Mameluke_Helmet_Metal_Cataphract_Varangian_Steel_Lamellae_R4_ne','Helmet_Nongold_Palette_R8'),
 ('Mameluke_Helmet_Metal_Cataphract_Varangian_Steel_Lamellae_R4_he','Helmet_Nongold_Palette_R8')]:
 mat=copy_material(oldname);n=mat.node_tree.nodes[nodename];n.inputs[1].default_value=(.06,.08,.105,1);n.inputs[2].default_value=(.095,.125,.165,1)
 changes[-1]['palette_node']=nodename;changes[-1]['palette']=[list(n.inputs[1].default_value),list(n.inputs[2].default_value)]
# Bracers/greaves: tint original metal map only, before the gold trim overlay.
mat=copy_material('Mameluke_Gold_Armor_Bindings_R15_limb');nt=mat.node_tree;gold=nt.nodes['Gold only on leather armor bindings R15'];source=gold.inputs[1].links[0].from_socket
cool=cool_source(mat,source,.045,.42);mix=new(mat,'ShaderNodeMixRGB','Steel only beneath original gold bindings');nt.links.new(nt.nodes['Image Texture.001'].outputs['Color'],mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(cool,mix.inputs[2]);nt.links.new(mix.outputs[0],gold.inputs[1])
# Shield: recolor the complete plate and eagle while retaining PBR weathering.
mat=copy_material('Seljuk_Shield_Original_PBR');tint_bsdf(mat,low=.035,high=.46)
# Helmet and sabre retain gold accents; sabre additionally preserves nonmetal grip.
for name in ('all-baked-mat','Sword'):
 mat=copy_material(name);nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');source=bs.inputs['Base Color'].links[0].from_socket;mask=preserve_gold_mask(mat,source)
 if name=='Sword':
  metal=new(mat,'ShaderNodeMath','Exclude nonmetal sabre handle');metal.operation='MULTIPLY';nt.links.new(mask,metal.inputs[0]);nt.links.new(bs.inputs['Metallic'].links[0].from_socket,metal.inputs[1]);mask=metal.outputs[0]
 tint_bsdf(mat,mask,low=.025,high=.46)
mat=copy_material('mail');tint_bsdf(mat,low=.025,high=.34)
mat=copy_material('br_iron');next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.21,.27,.34,1)
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r32/Mameluke_Blue_Grey_Steel_Study_R32.blend');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'changes':changes,'review_directory':'D:/CodexArt/shcde-mameluke-design/design_r32/review','scope':'Separate optional steel-color study. Blue-grey rider/horse plate armor, shield and eagle, nongold helmet/sabre, mail and stirrups. Original gold bindings, cloth, team masks, all roughness/metallic/normal maps, geometry and complete pose retained. No sprites or deployment.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R32 material variant saved',m['candidate_sha256'],flush=True)
