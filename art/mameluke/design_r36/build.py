"""Desaturated brass and charcoal armor with both trims, from R33/R34."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r36');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
LO=(.095,.023,.014,1);HI=(.155,.04,.025,1);MID=(.12,.03,.019,1)
def new(mat,kind,label):
 n=mat.node_tree.nodes.new(kind);n.name=label+' R36';n.label=n.name;return n
def mathnode(mat,op,a,b):
 n=new(mat,'ShaderNodeMath',op);n.operation=op
 for s,x in zip(n.inputs,(a,b)):
  if isinstance(x,(float,int)):s.default_value=x
  else:mat.node_tree.links.new(x,s)
 return n.outputs[0]
def gold_mask(mat,source):
 nt=mat.node_tree;rgb=new(mat,'ShaderNodeSeparateColor','Original gold metal channel classification');rgb.mode='RGB';nt.links.new(source,rgb.inputs[0]);r,g,b=[rgb.outputs[k] for k in ('Red','Green','Blue')]
 bright=mathnode(mat,'GREATER_THAN',r,.075);warm=mathnode(mat,'LESS_THAN',b,mathnode(mat,'MULTIPLY',r,.75));yellow=mathnode(mat,'GREATER_THAN',g,mathnode(mat,'MULTIPLY',r,.30));return mathnode(mat,'MULTIPLY',mathnode(mat,'MULTIPLY',bright,warm),yellow)
def red_relief(mat,source,label):
 nt=mat.node_tree;bw=new(mat,'ShaderNodeRGBToBW',label+' original wear');nt.links.new(source,bw.inputs[0]);level=new(mat,'ShaderNodeMapRange',label+' ruddy metal luminance');level.clamp=True
 for k,v in [('From Min',0),('From Max',.5),('To Min',.70),('To Max',1.05)]:level.inputs[k].default_value=v
 nt.links.new(bw.outputs[0],level.inputs['Value']);mix=new(mat,'ShaderNodeMixRGB',label+' deep ruddy red');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=MID;nt.links.new(level.outputs[0],mix.inputs[1]);return mix.outputs[0]
def protect_silver_from_red(mat,plate_mask=None):
 # Semantic plate regions, rather than color thresholds, separate silver
 # ornaments from brassy armor that otherwise resembles gold to R34.
 nt=mat.node_tree;mix=nt.nodes.get('Original gold metal becomes silver R34')
 if not mix:return
 old=mix.inputs[0].links[0].from_socket
 if plate_mask is None:plate_mask=nt.nodes['Dark_Metal_Only_On_Original_Plate_Fields_R8'].inputs[0].links[0].from_socket
 bindings=nt.nodes['Verified leather armor bindings mask R15'].outputs[0]
 guard=mathnode(mat,'MAXIMUM',mathnode(mat,'SUBTRACT',1,plate_mask),bindings)
 nt.links.new(mathnode(mat,'MULTIPLY',old,guard),mix.inputs[0])
variants=[]
for finish,LO,HI,MID in [
 ('brass',(.105,.09,.059,1),(.18,.156,.108,1),(.14,.121,.081,1)),
 ('charcoal',(.012,.013,.014,1),(.026,.029,.033,1),(.019,.021,.024,1))]:
 for trim,roundno in [('gold',33),('silver',34)]:
  parent=json.loads((H.parent/f'design_r{roundno}'/'manifest.json').read_text());base=next(v for v in parent['variants'] if v['finish']=='warm');src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;changes=[]
  def copy_for(obname):
   old=bpy.data.objects[obname].material_slots[0].material;old.use_fake_user=True;mat=old.copy();mat.name=f'R36_{finish}_{trim}_'+old.name;bindings=[]
   for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render:continue
    for i,s in enumerate(ob.material_slots):
     if s.material==old:s.link='OBJECT';s.material=mat;bindings.append([ob.name,i])
   assert bindings;changes.append({'original_material':old.name,'candidate_material':mat.name,'bindings':bindings,'changed_inputs':[]});return mat
  mat=copy_for('Mameluke_Dark_Metal_Lamellar_R8');n=mat.node_tree.nodes['Original_Plate_Detail_Helmet_Dark_Metal_R8'];n.inputs[1].default_value=LO;n.inputs[2].default_value=HI;changes[-1]['changed_inputs']=[[n.name,1],[n.name,2]];protect_silver_from_red(mat)
  for obname in ('Cataphract_R6_Front_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor'):
   mat=copy_for(obname);n=mat.node_tree.nodes['Helmet_Nongold_Palette_R8'];n.inputs[1].default_value=LO;n.inputs[2].default_value=HI;changes[-1]['changed_inputs']=[[n.name,1],[n.name,2]]
  mat=copy_for('Cataphract_Varangian_Bracers_Greaves_Boots_R2');nt=mat.node_tree;gold=nt.nodes['Gold only on leather armor bindings R15'];source=gold.inputs[1].links[0].from_socket
  non_gold=mathnode(mat,'SUBTRACT',1,gold_mask(mat,source));metal=mathnode(mat,'GREATER_THAN',nt.nodes['Image Texture.001'].outputs['Color'],.45);mask=mathnode(mat,'MULTIPLY',non_gold,metal)
  mix=new(mat,'ShaderNodeMixRGB','Ruddy original limb steel only');nt.links.new(mask,mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(red_relief(mat,source,'Limb plates'),mix.inputs[2]);nt.links.new(mix.outputs[0],gold.inputs[1]);protect_silver_from_red(mat,mask)
  mat=copy_for('Mameluke_Lower_Helmet_R14');n=mat.node_tree.nodes['Matching helmet steel R33'];n.inputs[2].default_value=MID;changes[-1]['changed_inputs']=[[n.name,2]]
  mat=copy_for('Mameluke_Seljuk_Eagle_Shield_R28');nt=mat.node_tree;n=nt.nodes['Gild only six original eagles R33'];source=n.inputs[1].links[0].from_socket;nt.links.new(red_relief(mat,source,'Shield plate'),n.inputs[1])
  dest=D/f'Mameluke_{finish.title()}_{trim.title()}_Trim_R36.blend';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  variants.append({'finish':f'{finish}_{trim}','trim':trim,'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'changes':changes})
m={'variants':variants,'plate_palettes_linear':{'brass':[[.105,.09,.059],[.18,.156,.108]],'charcoal':[[.012,.013,.014],[.026,.029,.033]]},'review_directory':str(D/'review'),'scope':'Four extra desaturated brass/charcoal black armor finishes, each gold or silver trim. All geometry/pose/cloth/team masks, PBR maps and original ornament masks preserved. Silver selector uses original plate and gold-binding region masks so brass plate color cannot be mistaken for trim. No sprite/game changes.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R36 four brass and charcoal trim variants saved',flush=True)
