"""Both finishes: alternating existing crown ornaments and gold shield eagles."""
import bpy,json,hashlib,math,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r33');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
probe=json.loads((H/'probe.json').read_text());helmet='Mameluke_Lower_Helmet_R14';shield='Mameluke_Seljuk_Eagle_Shield_R28'
hp=probe[helmet];strips=sorted([c for c in hp['components'] if c['vertices']==274 and c['bounds'][1][2]>2.3 and c['bounds'][0][2]>.4],key=lambda c:math.atan2(c['center'][1]+.0373935,c['center'][0]))
assert len(strips)==15
# Preserve the actual 15-ray topology. Alternate whole ornaments, never slice
# through a raised motif. An odd ring necessarily has one same-color seam.
steel_ids=[c['id'] for i,c in enumerate(strips) if i%2==0];gold_ids=[c['id'] for i,c in enumerate(strips) if i%2==1]
sp=probe[shield];eagle_ids=[c['id'] for c in sp['components'] if c['median_color'][0]>.13 and math.hypot(c['center'][0],c['center'][2])>.5]
assert len([c for c in sp['components'] if c['id'] in eagle_ids and c['vertices']==7330])==6
hm=np.load(D/'probe'/f'{helmet}_mesh.npz');sm=np.load(D/'probe'/f'{shield}_mesh.npz')
helmet_tag=np.where(hm['face_colors'][:,0]>.4,1,0).astype(np.float32);helmet_tag[np.isin(hm['face_components'],steel_ids)]=2
shield_mask=np.isin(sm['face_components'],eagle_ids).astype(np.float32)
def new(mat,kind,name):
 n=mat.node_tree.nodes.new(kind);n.name=name+' R33';n.label=n.name;return n
def attr(mat,name):
 n=new(mat,'ShaderNodeAttribute',name);n.attribute_name=name;return n.outputs['Fac']
def mathnode(mat,op,a,b):
 n=new(mat,'ShaderNodeMath',op);n.operation=op
 for s,x in zip(n.inputs,(a,b)):
  if isinstance(x,(float,int)):s.default_value=x
  else:mat.node_tree.links.new(x,s)
 return n.outputs[0]
def textured_color(mat,source,color,label):
 nt=mat.node_tree;bw=new(mat,'ShaderNodeRGBToBW',label+' relief');nt.links.new(source,bw.inputs[0]);value=new(mat,'ShaderNodeMapRange',label+' relief range');value.clamp=True
 for k,v in [('From Min',0),('From Max',.30),('To Min',.80),('To Max',1.12)]:value.inputs[k].default_value=v
 nt.links.new(bw.outputs[0],value.inputs['Value']);mul=new(mat,'ShaderNodeMixRGB',label);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(*color,1);nt.links.new(value.outputs[0],mul.inputs[1]);return mul.outputs[0]
variants=[]
for finish,roundno in [('warm',31),('blue_grey',32)]:
 base=json.loads((H.parent/f'design_r{roundno}'/'manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0
 changes=[]
 for obname,tags,attribute in [(helmet,helmet_tag,'Mameluke_Crown_Finish_R33'),(shield,shield_mask,'Seljuk_Shield_Eagles_R33')]:
  ob=bpy.data.objects[obname];assert len(ob.data.polygons)==len(tags);a=ob.data.attributes.new(attribute,'FLOAT','FACE');a.data.foreach_set('value',tags)
  old=ob.material_slots[0].material;old.use_fake_user=True;mat=old.copy();mat.name=f'Mameluke_{finish}_{"Alternating_Crown" if obname==helmet else "Gold_Shield_Eagles"}_R33';ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat;nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');region=attr(mat,attribute)
  if obname==helmet:
   original=nt.nodes['Image Texture.002'].outputs['Color'];steel=(.027,.023,.012) if finish=='warm' else (.075,.10,.135)
   basecolor=textured_color(mat,original,steel,'Matching helmet steel');gold=mathnode(mat,'COMPARE',region,1);gold.node.inputs[2].default_value=.1
   mix=new(mat,'ShaderNodeMixRGB','Original gold only on retained decorations');nt.links.new(gold,mix.inputs[0]);nt.links.new(basecolor,mix.inputs[1]);nt.links.new(original,mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
  else:
   original=nt.nodes['Image Texture'].outputs['Color'];gold=textured_color(mat,original,(.42,.225,.055),'Weathered gold eagle relief');basecolor=bs.inputs['Base Color'].links[0].from_socket
   mix=new(mat,'ShaderNodeMixRGB','Gild only six original eagles');nt.links.new(region,mix.inputs[0]);nt.links.new(basecolor,mix.inputs[1]);nt.links.new(gold,mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
   assert not bs.inputs['Metallic'].is_linked;oldmetal=bs.inputs['Metallic'].default_value;metal=mathnode(mat,'MULTIPLY',region,.90-oldmetal);metal=mathnode(mat,'ADD',metal,oldmetal);nt.links.new(metal,bs.inputs['Metallic'])
  changes.append({'object':obname,'original_material':old.name,'candidate_material':mat.name,'attribute':attribute,'attribute_values_sha256':hashlib.sha256(tags.tobytes()).hexdigest(),'original_faces':len(tags)})
 dest=D/f'Mameluke_{finish}_Alternating_Helmet_Gold_Eagles_R33.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({'finish':finish,'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'changes':changes})
m={'variants':variants,'review_directory':str(D/'review'),'steel_crown_components':steel_ids,'gold_crown_components':gold_ids,'crown_existing_ray_count':15,'crown_alternation':'7 gold / 8 matching steel existing rays; original tip and other gold ornaments retained. Odd original ring has one adjacent steel pair. No geometry changes.','shield_eagle_components':eagle_ids,'shield_eagle_count':6,'scope':'Two separate static finishes. Helmet shell/nasal metal matches each finish; alternating actual crown rays; six shield eagle emblems gold. All cloth, pose, equipment fits, mesh/UV/skin/normals and original packed maps preserved. No sprite/game changes.','installed':False,'author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R33 both finish variants saved',flush=True)
