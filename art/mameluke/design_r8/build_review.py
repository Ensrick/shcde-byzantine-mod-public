"""Center uniform helmet, hide collar patch, match nongold dark metal finish."""
import bpy, sys, json, hashlib, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((HERE.parent/'design_r7/manifest.json').read_text());p=Path(m['candidate'])
assert sha(p)==m['candidate_sha256']=='baac9726aa8633bc4836dced9fde0e89dc821df8c5404c012e1bbc05d1e95c35'
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
probe=json.loads((HERE/'probe.json').read_text())
F=Matrix(json.loads((HERE.parent/'design_r6/measurements.json').read_text())['anatomical_head_frame'])
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
oldposes=poses()
def geometry(o):
 return hashlib.sha256(np.array([v.co[:] for v in o.data.vertices]).tobytes()+np.array([i for f in o.data.polygons for i in f.vertices],dtype=np.int32).tobytes()+b''.join(np.array([i.uv[:] for i in l.data]).tobytes() for l in o.data.uv_layers)).hexdigest()
oldgeometry={o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
helmet=bpy.data.objects[m['active_helmet']];helm_old=helmet.name
newhelm=helmet.copy();newhelm.name='Mameluke_Centered_Uniform_Helmet_R8';bpy.context.scene.collection.objects.link(newhelm)
# Align the source symmetry axis to the actual brow-level skull section.
axis=Vector(probe['point_center_head_local'])
skull=(Vector(probe['head_band_centers'][1]['bounds_center'])+Vector(probe['head_band_centers'][2]['bounds_center']))/2
delta=Vector((skull.x-axis.x,skull.y-axis.y,0));newhelm.matrix_world.translation+=F.to_3x3() @ delta
helmet.hide_render=True;helmet.hide_set(True);newhelm.hide_render=False;newhelm.hide_set(False)
collar=bpy.data.objects['Byzantine_Mail_Gorget'];assert len(collar.data.vertices)==68
collar.hide_render=True;collar.hide_set(True)
oldarmor=bpy.data.objects['Mameluke_Lamellar_Without_Diagonal_Belt_R5']
armor=oldarmor.copy();armor.data=oldarmor.data.copy();armor.name='Mameluke_Dark_Metal_Lamellar_R8';bpy.context.scene.collection.objects.link(armor)
oldarmor.hide_render=True;oldarmor.hide_set(True);armor.hide_render=False;armor.hide_set(False)
mat=oldarmor.data.materials[0].copy();mat.name='Mameluke_Helmet_Matched_Dark_Metal_R8';armor.data.materials[0]=mat
q=probe['nongold_crown_samples']['rgb_quantiles'];rough=probe['nongold_crown_samples']['roughness_quantiles']
srgb=lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
palette=[[srgb(c) for c in row]+[1] for row in (q[0],q[2])]
nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
field=nt.nodes['Original_Plate_Detail_Dark_Leather'];field.name='Original_Plate_Detail_Helmet_Dark_Metal_R8'
field.inputs[1].default_value=palette[0];field.inputs[2].default_value=palette[1]
mask=nt.nodes['Leather_Only_On_Original_Plate_Fields'].inputs[0].links[0].from_socket
nt.nodes['Leather_Only_On_Original_Plate_Fields'].name='Dark_Metal_Only_On_Original_Plate_Fields_R8'
def mathnode(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate((a,b)):
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
color_mix=nt.nodes['Dark_Metal_Only_On_Original_Plate_Fields_R8']
original_color=color_mix.inputs[1].links[0].from_socket
metaltex=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'metallic' in n.image.name.lower())
channels=nt.nodes.new('ShaderNodeSeparateColor');channels.mode='RGB';nt.links.new(original_color,channels.inputs[0])
gold=mathnode('MULTIPLY',mathnode('GREATER_THAN',channels.outputs['Red'],.25),mathnode('GREATER_THAN',channels.outputs['Red'],mathnode('MULTIPLY',channels.outputs['Blue'],1.8)))
other_metal=mathnode('MULTIPLY',mathnode('GREATER_THAN',metaltex.outputs['Color'],.5),mathnode('SUBTRACT',1,gold))
mask=mathnode('MAXIMUM',mask,other_metal);nt.links.new(mask,color_mix.inputs[0])
def replace_field(name,value):
 old=bs.inputs[name].links[0].from_socket
 out=mathnode('ADD',old,mathnode('MULTIPLY',mask,mathnode('SUBTRACT',value,old)))
 nt.links.new(out,bs.inputs[name])
replace_field('Metallic',.9)
noise=nt.nodes['Subtle_Leather_Roughness_Grain'];noise.name='Dark_Metal_Roughness_Grain_R8'
roughout=mathnode('ADD',rough[0],mathnode('MULTIPLY',noise.outputs['Fac'],rough[2]-rough[0]))
replace_field('Roughness',roughout);replace_field('Coat Weight',0)
mat['finish']='Matched to sampled nongold Seljuk crown: dark aged metal, metallic .9, supplied roughness range; original lamellar UV/normal detail retained.'
# Matching horse plate finish, preserving saddle, harness, blanket and horse coat.
horse=[];material_pairs={}
for o in bpy.context.scene.objects:
 if o.hide_render or o.type!='MESH' or not any(o.name.startswith(n) for n in ('Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure')):continue
 for slot in o.material_slots:
  src=slot.material
  if src.name not in material_pairs:
   nm=src.copy();nm.name='Mameluke_Helmet_Metal_'+src.name
   hn=nm.node_tree;hb=next(n for n in hn.nodes if n.type=='BSDF_PRINCIPLED')
   original=hb.inputs['Base Color'].links[0].from_socket if hb.inputs['Base Color'].is_linked else None
   ramp=hn.nodes.new('ShaderNodeMixRGB');ramp.name='Helmet_Nongold_Palette_R8';ramp.inputs[1].default_value=palette[0];ramp.inputs[2].default_value=palette[1]
   if original:
    bw=hn.nodes.new('ShaderNodeRGBToBW');hn.links.new(original,bw.inputs[0]);hn.links.new(bw.outputs[0],ramp.inputs[0])
   else:ramp.inputs[0].default_value=.5
   hn.links.new(ramp.outputs[0],hb.inputs['Base Color'])
   for name,value in [('Metallic',.9),('Roughness',float(np.mean(rough))),('Coat Weight',0)]:
    for link in list(hb.inputs[name].links):hn.links.remove(link)
    hb.inputs[name].default_value=value
   material_pairs[src.name]=nm
  slot.link='OBJECT';slot.material=material_pairs[src.name]
 horse.append(o.name)
assert len(horse)==5
# Separate bracer/greave/boot armor uses its own material: preserve its leather.
limb=bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2'];limb_materials=[]
for slot in limb.material_slots:
 src=slot.material;nm=src.copy();nm.name='Mameluke_Helmet_Matched_Limb_Metal_R8'
 hn=nm.node_tree;hb=next(n for n in hn.nodes if n.type=='BSDF_PRINCIPLED')
 original=hb.inputs['Base Color'].links[0].from_socket
 mt=next(n for n in hn.nodes if n.type=='TEX_IMAGE' and n.image and 'metallic' in n.image.name.lower())
 selected=hn.nodes.new('ShaderNodeMath');selected.operation='GREATER_THAN';hn.links.new(mt.outputs['Color'],selected.inputs[0]);selected.inputs[1].default_value=.5
 bw=hn.nodes.new('ShaderNodeRGBToBW');hn.links.new(original,bw.inputs[0])
 ramp=hn.nodes.new('ShaderNodeMixRGB');ramp.inputs[1].default_value=palette[0];ramp.inputs[2].default_value=palette[1];hn.links.new(bw.outputs[0],ramp.inputs[0])
 mix=hn.nodes.new('ShaderNodeMixRGB');hn.links.new(selected.outputs[0],mix.inputs[0]);hn.links.new(original,mix.inputs[1]);hn.links.new(ramp.outputs[0],mix.inputs[2]);hn.links.new(mix.outputs[0],hb.inputs['Base Color'])
 # Float blends leave the donor leather response intact outside steel texels.
 for name,value in [('Metallic',.9),('Roughness',float(np.mean(rough))),('Coat Weight',0)]:
  old=hb.inputs[name].links[0].from_socket if hb.inputs[name].is_linked else float(hb.inputs[name].default_value)
  add=hn.nodes.new('ShaderNodeMath');add.operation='SUBTRACT';add.inputs[0].default_value=value
  if isinstance(old,float):add.inputs[1].default_value=old
  else:hn.links.new(old,add.inputs[1])
  mul=hn.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';hn.links.new(selected.outputs[0],mul.inputs[0]);hn.links.new(add.outputs[0],mul.inputs[1])
  final=hn.nodes.new('ShaderNodeMath');final.operation='ADD';hn.links.new(mul.outputs[0],final.inputs[1])
  if isinstance(old,float):final.inputs[0].default_value=old
  else:hn.links.new(old,final.inputs[0])
  hn.links.new(final.outputs[0],hb.inputs[name])
 slot.link='OBJECT';slot.material=nm;limb_materials.append(nm.name)
bpy.context.view_layer.update()
for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
for name,fp in oldgeometry.items():assert geometry(bpy.data.objects[name])==fp,name
assert geometry(armor)==oldgeometry[oldarmor.name] and poses()==oldposes
relative=newhelm.matrix_world.to_3x3() @ bpy.data.objects[m['original_helmet']].matrix_world.to_3x3().inverted()
sv=np.linalg.svd(np.array(relative),compute_uv=False);assert max(abs(sv-.88))<1e-6
(HERE/'_work').mkdir(exist_ok=True);candidate=HERE/'_work/Mameluke_Centered_Helmet_Dark_Metal_R8.blend'
names={'helmet':newhelm.name,'oldhelmet':helm_old,'armor':armor.name,'oldarmor':oldarmor.name,'collar':collar.name}
normal_link=bs.inputs['Normal'].links[0].from_node.name
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
assert bpy.data.objects[names['collar']].hide_render
assert poses()==oldposes
for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
for name,fp in oldgeometry.items():assert geometry(bpy.data.objects[name])==fp,name
assert not bpy.data.objects[names['helmet']].hide_render and not bpy.data.objects[names['armor']].hide_render
assert bpy.data.objects[names['helmet']].data==bpy.data.objects[names['oldhelmet']].data
manifest={'source':str(p),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active':names,
 'helmet_translation_head_local_m':list(delta),'helmet_uniform_scale':.88,'singular_values':sv.tolist(),
 'removed_collar_object':names['collar'],'removed_collar_vertices':68,'nongold_helmet_sample':probe['nongold_crown_samples'],
 'plate_palette_linear':palette,'horse_plate_objects':horse,'limb_metal_object':'Cataphract_Varangian_Bracers_Greaves_Boots_R2','limb_metal_materials':limb_materials,'preserved_original_transforms':len(worlds),'preserved_original_mesh_uv_fingerprints':len(oldgeometry),
 'both_rig_poses_preserved':True,'helmet_gold_material_unchanged':True,'lamellar_normal_node_preserved':normal_link,
 'coverage':'Saved static 3D fit/material/visibility checks and multi-angle Cycles review; no action, sprite or game verification.','author_review':'pending','installed':False}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## candidate saved',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R8_Review');receipt=[]
for view,d,target,ortho,size in [('front',(0,1,-.08),(0,-.33,1.99),1.45,(720,800)),('side',(-1,0,-.08),(0,-.33,1.99),1.45,(720,800)),('rear',(0,-1,-.08),(0,-.33,1.99),1.45,(720,800)),('quarter',(-.6,1,-.10),(0,-.33,1.99),1.45,(720,800)),('mounted',(-.6,1,-.10),(0,-.28,1.40),3.30,(800,900))]:
 gk.aim_camera(cam,Vector(target),Vector(d).normalized(),ortho);out=HERE/'review'/f'{view}.png';gk.render_png(cam,out,size)
 receipt.append({'view':view,'path':str(out),'sha256':sha(out)});print('## rendered',view,flush=True)
(HERE/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
