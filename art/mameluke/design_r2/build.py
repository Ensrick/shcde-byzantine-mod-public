"""R2 leather scale, folded wrap and real saber; original hands/body untouched."""
import bpy,json,sys,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=HERE/'_source/baseline.blend';assert sha(source)=='e19e3f84079010e272663a75ec026bd32682617545e49a5f0e42d517b7a1c6fe'
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pose={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones}
# Copy material before changing its bounded scale field; original leather and
# gold straps remain on their original nodes outside that field.
armor=bpy.data.objects['Mameluke_Scale_Armor_Backing'];mat=armor.data.materials[0].copy();mat.name='Mameluke_Leather_Laminated_Scale';armor.data.materials[0]=mat;nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');surface=bs.inputs['Base Color'].links[0].from_node;assert surface.type=='MIX_RGB';scale_color=surface.inputs[2].links[0].from_node;mask=surface.inputs[0].links[0].from_socket
assert scale_color.type=='MIX_RGB';scale_color.name='Mameluke_Scale_Leather_Shading';scale_color.inputs[1].default_value=(.020,.008,.0035,1);scale_color.inputs[2].default_value=(.19,.078,.028,1)
grain=nt.nodes.new('ShaderNodeTexNoise');grain.name='Mameluke_Leather_Pores';grain.inputs['Scale'].default_value=330;grain.inputs['Detail'].default_value=3;grain.inputs['Roughness'].default_value=.75
color=nt.nodes.new('ShaderNodeMixRGB');color.name='Mameluke_Leather_Grain_Color';color.blend_type='MULTIPLY';color.inputs[0].default_value=.3;nt.links.new(scale_color.outputs[0],color.inputs[1]);nt.links.new(grain.outputs['Fac'],color.inputs[2]);nt.links.new(color.outputs[0],surface.inputs[2])
def mathnode(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,x in enumerate([a,b]):
  if isinstance(x,(float,int)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
# Keep the exact external original finish, but no metal response in scale field.
oldmetal=bs.inputs['Metallic'].links[0].from_socket;oldrough=bs.inputs['Roughness'].links[0].from_socket
nt.links.new(mathnode('MULTIPLY',oldmetal,mathnode('SUBTRACT',1,mask)),bs.inputs['Metallic'])
rough=mathnode('ADD',.52,mathnode('MULTIPLY',grain.outputs['Fac'],.13));nt.links.new(mathnode('ADD',oldrough,mathnode('MULTIPLY',mask,mathnode('SUBTRACT',rough,oldrough))),bs.inputs['Roughness'])
normal=bs.inputs['Normal'].links[0].from_socket;pores=nt.nodes.new('ShaderNodeBump');pores.name='Mameluke_Leather_Fine_Grain';pores.inputs['Strength'].default_value=.22;pores.inputs['Distance'].default_value=.0006;nt.links.new(normal,pores.inputs['Normal']);nt.links.new(grain.outputs['Fac'],pores.inputs['Height'])
keepnormal=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(mask,keepnormal.inputs[0]);nt.links.new(normal,keepnormal.inputs[1]);nt.links.new(pores.outputs[0],keepnormal.inputs[2]);nt.links.new(keepnormal.outputs[0],bs.inputs['Normal'])
# Preserve the donor outside the scale mask, including its coat controls.
oldcoat=bs.inputs['Coat Weight'].default_value
nt.links.new(mathnode('ADD',oldcoat,mathnode('MULTIPLY',mask,.025-oldcoat)),bs.inputs['Coat Weight'])
# A beveled overlapping edge replaces the old shallow continuous sawtooth.
# Fine pores are secondary; the broad layer relief must survive sprite size.
scale_bumps=[n for n in nt.nodes if n.type=='BUMP' and abs(n.inputs['Distance'].default_value-.003)<1e-6]
assert len(scale_bumps)==1
layer=scale_bumps[0];h=layer.inputs['Height'].links[0].from_socket
edge=nt.nodes.new('ShaderNodeMapRange');edge.clamp=True;edge.interpolation_type='SMOOTHSTEP'
nt.links.new(h,edge.inputs['Value']);edge.inputs['From Min'].default_value=.055;edge.inputs['From Max'].default_value=.15
height=mathnode('MULTIPLY',edge.outputs[0],mathnode('ADD',.38,mathnode('MULTIPLY',h,.62)))
nt.links.new(height,layer.inputs['Height']);layer.inputs['Strength'].default_value=.72;layer.inputs['Distance'].default_value=.0045
mat['armor_variant']='scale';mat['armor_finish']='brown laminated leather, grain, layered relief, non-metallic'
# Wider actual wrap with several irregular, layered horizontal folds.
old=bpy.data.objects['Mameluke_Cloth_Waist_Wrap'];co=np.array([v.co[:] for v in old.data.vertices]);center=(co.min(0)+co.max(0))/2;rx=(co[:,0].max()-co[:,0].min())/2+.009;ry=(co[:,1].max()-co[:,1].min())/2+.008;z=center[2];N=144;rows=33;vs=[];fs=[]
for j in range(rows):
 t=j/(rows-1);h=(t-.5)*.168
 for i in range(N):
  a=i/N*2*math.pi;crease=.0065*math.cos(t*math.pi*10+.38*math.sin(a*2))+.002*math.sin(a*5+t*7);edge=(.4+.6*math.sin(math.pi*t));ripple=crease*edge
  vs.append((center[0]+(rx+ripple)*math.cos(a),center[1]+(ry+ripple)*math.sin(a),z+h+.008*math.sin(a+.4)+.004*math.sin(2*a+t*3)))
for j in range(rows-1):
 for i in range(N):k=j*N+i;fs.append((k,j*N+(i+1)%N,(j+1)*N+(i+1)%N,k+N))
mesh=bpy.data.meshes.new('Mameluke_Broad_Folded_Wrap_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();wrap=bpy.data.objects.new('Mameluke_Broad_Folded_Cloth_Wrap_R2',mesh);bpy.context.scene.collection.objects.link(wrap);wrap.parent=rig;wrap.matrix_world=old.matrix_world.copy();vg=wrap.vertex_groups.new(name='pelvis');vg.add(list(range(len(vs))),1,'REPLACE');am=wrap.modifiers.new('Pelvis_Attachment','ARMATURE');am.object=rig;so=wrap.modifiers.new('Cloth_Thickness','SOLIDIFY');so.thickness=.0025
for p in mesh.polygons:p.use_smooth=True
cloth=old.data.materials[0].copy();cloth.name='Mameluke_Textured_Folded_Sash_Team';wrap.data.materials.append(cloth);old.hide_render=True;old.hide_set(True);cnt=cloth.node_tree;cb=cnt.nodes['Principled BSDF'];rgb=cnt.nodes['SHCDE_Team_Color'].outputs[0]
tex=cnt.nodes.new('ShaderNodeTexNoise');tex.name='Woven_Cloth_Grain';tex.inputs['Scale'].default_value=480;tex.inputs['Detail'].default_value=2;cm=cnt.nodes.new('ShaderNodeMixRGB');cm.blend_type='MULTIPLY';cm.inputs[0].default_value=.25;cnt.links.new(rgb,cm.inputs[1]);cnt.links.new(tex.outputs['Fac'],cm.inputs[2]);cnt.links.new(cm.outputs[0],cb.inputs['Base Color']);cb.inputs['Roughness'].default_value=.86
oldnormal=cb.inputs['Normal'].links[0].from_socket;fine=cnt.nodes.new('ShaderNodeBump');fine.inputs['Strength'].default_value=.18;fine.inputs['Distance'].default_value=.00025;cnt.links.new(oldnormal,fine.inputs['Normal']);cnt.links.new(tex.outputs['Fac'],fine.inputs['Height']);cnt.links.new(fine.outputs[0],cb.inputs['Normal'])
# Saber uses its real handle center, aligned with the preserved native grip.
with bpy.data.libraries.load(str(HERE/'_work/sabre_source.blend'),link=False) as (src,dst):dst.objects=['Sword']
sabre=dst.objects[0];bpy.context.scene.collection.objects.link(sabre);sabre.name='Mameluke_Sabre';sabre.animation_data_clear();sabre.parent=None
mace=bpy.data.objects['Cataphract_Mace'];grip=Vector((-.064,0,-.004));target=mace.matrix_world@Vector((0,0,.12));C=Matrix(((0,0,-1),(0,1,0),(1,0,0))).to_4x4();scale=.96
sabre.matrix_world=mace.matrix_world@Matrix.Translation((0,0,.12))@C@Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation(-grip)
world=sabre.matrix_world.copy();sabre.parent=rig;sabre.parent_type='BONE';sabre.parent_bone='hand_r';bpy.context.view_layer.update();sabre.matrix_world=world;mace.hide_render=True;mace.hide_set(True)
assert pose=={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones};assert (sabre.matrix_world@grip-target).length<1e-5
bpy.ops.file.pack_all();dest=HERE/'_work/Mameluke_Scale_Leather_R2.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(HERE/'manifest.json').write_text(json.dumps({'source_scene':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),'scope':'Leather scale material, wider folded actual sash and native-parented saber; same mounted body/pose/horse. Helmet/shield identity awaiting author clarification.','armor_variant':'scale; original lamellar retained separately in R1 donor','sash_height_m':.168,'old_sash_height_m':float(np.ptp(co[:,2])),'sash_vertices':len(vs),'sabre_grip_local':list(grip),'sabre_world_grip':list(target),'sabre_grip_alignment_mm':(sabre.matrix_world@grip-target).length*1000,'rider_pose_unchanged':True,'author_review':'pending'},indent=2));print('## leather scale, folded sash and saber saved',flush=True)
