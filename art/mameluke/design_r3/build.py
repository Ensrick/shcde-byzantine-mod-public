"""Original Cataphract plate pattern, dark glossy leather material only."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=HERE/'_source/baseline.blend'
assert sha(source)=='a871fd8e9af78b76be129f16fbfc0e4ac942b94f8b14c5d1b1619fa2e8873f41'
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
donor=bpy.data.objects['Cataphract_Varangian_Torso_R1']
prior=bpy.data.objects['Mameluke_Scale_Armor_Backing']
assert [v.co[:] for v in donor.data.vertices]==[v.co[:] for v in prior.data.vertices]
armor=prior.copy();armor.data=prior.data.copy();armor.name='Mameluke_Original_Lamellar_Leather_R3'
bpy.context.scene.collection.objects.link(armor);armor.hide_render=False;armor.hide_set(False)
prior.hide_render=True;prior.hide_set(True)
# Restore actual donor material, including its original rectangular plate
# albedo, lace holes, normals and roughness. No scale shader is carried over.
armor.data.materials.clear()
for mat in donor.data.materials:armor.data.materials.append(mat)
mat=donor.data.materials[0].copy();mat.name='Mameluke_Dark_Glossy_Leather_Original_Lamellar_R3'
armor.data.materials[0]=mat;nt=mat.node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
old={name:bs.inputs[name].links[0].from_socket if bs.inputs[name].is_linked else float(bs.inputs[name].default_value) for name in ('Metallic','Roughness','Coat Weight','Coat Roughness')}
original=bs.inputs['Base Color'].links[0].from_socket
normal=bs.inputs['Normal'].links[0].from_socket
def mathnode(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,value in enumerate((a,b)):
  if isinstance(value,(int,float)):n.inputs[i].default_value=value
  else:nt.links.new(value,n.inputs[i])
 return n.outputs[0]
def blend(a,b,mask):return mathnode('ADD',a,mathnode('MULTIPLY',mask,mathnode('SUBTRACT',b,a)))
uv=nt.nodes.new('ShaderNodeTexCoord');xy=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],xy.inputs[0])
U,V=xy.outputs['X'],xy.outputs['Y']
chest=mathnode('MULTIPLY',mathnode('GREATER_THAN',V,.665),mathnode('LESS_THAN',U,.687))
shoulder=mathnode('MULTIPLY',mathnode('MULTIPLY',mathnode('GREATER_THAN',V,.32),mathnode('LESS_THAN',V,.52)),mathnode('LESS_THAN',U,.37))
# Whole verified plate islands, including their worn borders. A metallic-map
# threshold alone leaves the source's worn steel edges as silver patches.
mask=mathnode('MAXIMUM',chest,shoulder)
bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(original,bw.inputs[0])
remap=nt.nodes.new('ShaderNodeMapRange');remap.clamp=True;nt.links.new(bw.outputs[0],remap.inputs['Value'])
remap.inputs['From Min'].default_value=.02;remap.inputs['From Max'].default_value=.60
leather=nt.nodes.new('ShaderNodeMixRGB');leather.name='Original_Plate_Detail_Dark_Leather'
leather.inputs[1].default_value=(.012,.0035,.0012,1);leather.inputs[2].default_value=(.10,.031,.0085,1)
nt.links.new(remap.outputs[0],leather.inputs[0])
color=nt.nodes.new('ShaderNodeMixRGB');color.name='Leather_Only_On_Original_Plate_Fields'
nt.links.new(mask,color.inputs[0]);nt.links.new(original,color.inputs[1]);nt.links.new(leather.outputs[0],color.inputs[2]);nt.links.new(color.outputs[0],bs.inputs['Base Color'])
noise=nt.nodes.new('ShaderNodeTexNoise');noise.name='Subtle_Leather_Roughness_Grain';noise.inputs['Scale'].default_value=300;noise.inputs['Detail'].default_value=2
rough=mathnode('ADD',.26,mathnode('MULTIPLY',noise.outputs['Fac'],.08))
nt.links.new(blend(old['Metallic'],0,mask),bs.inputs['Metallic'])
nt.links.new(blend(old['Roughness'],rough,mask),bs.inputs['Roughness'])
nt.links.new(blend(old['Coat Weight'],.22,mask),bs.inputs['Coat Weight'])
nt.links.new(blend(old['Coat Roughness'],.24,mask),bs.inputs['Coat Roughness'])
assert bs.inputs['Normal'].links[0].from_socket==normal
mat['finish']='Dark warm leather, nonmetallic, moderate polished sheen; original plate/cord normal and albedo detail'
mat['pattern']='Original Cataphract rectangular lamellar, no procedural scale pattern'
# Nonzero plate selection proof from original UV fields, no atlas pixel edits.
selected=0
for p in armor.data.polygons:
 if p.material_index!=0:continue
 coords=[armor.data.uv_layers.active.data[i].uv for i in p.loop_indices];u=sum(c.x for c in coords)/len(coords);v=sum(c.y for c in coords)/len(coords)
 if (v>.665 and u<.687) or (.32<v<.52 and u<.37):selected+=1
assert selected>100,selected
bpy.ops.file.pack_all();dest=HERE/'_work/Mameluke_Original_Lamellar_Dark_Leather_R3.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(HERE/'manifest.json').write_text(json.dumps({'source_scene':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),'original_cataphract_donor':'Cataphract_Varangian_Torso_R1','active_armor':armor.name,'armor_material':mat.name,'selected_plate_field_faces':selected,'scope':'Restore original Cataphract lamellar pattern/normals; dark glossy leather plate material only. R2 sash, sabre, pose and horse retained. Helmet/shield unresolved.','author_review':'pending','installed':False},indent=2))
print('## original lamellar / glossy dark leather saved; selected faces',selected,flush=True)
