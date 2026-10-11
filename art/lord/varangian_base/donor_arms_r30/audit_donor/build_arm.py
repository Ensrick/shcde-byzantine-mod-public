"""Separate real-donor sleeve/shoulder prototype on the immutable guarded Lord rig."""
import bpy,bmesh,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk,render_sprites as rs,game_team_tint
from guard import source_guard
from clavicle_guard import check_clavicles
from model_signature import signature
from evidence import write_evidence
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);assert sha(source)=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
baseline=signature();reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
source_guard(rig,arm,reset);check_clavicles(rig,profile)
def extract(obj,ids,name):
 new=obj.copy();new.data=obj.data.copy();new.name=name;s.collection.objects.link(new)
 bm=bmesh.new();bm.from_mesh(new.data);bm.verts.ensure_lookup_table();a=bm.verts.layers.int.new('R30_original_source_vertex')
 for v in bm.verts:v[a]=v.index+1
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in ids],context='VERTS');bm.to_mesh(new.data);bm.free();new.data.update()
 return new
# Keep the actual equipped source hands and a short original wrist transition.
# This is a topology subset with identical raw vertices/UV/weights/materials;
# no finger or wrist pose is edited and the protected full arm stays intact.
names={g.index:g.name for g in arm.vertex_groups};prefix=('hand_','thumb_','index_','middle_','ring_','pinky_')
shares={v.index:sum(g.weight for g in v.groups if names[g.group].startswith(prefix)) for v in arm.data.vertices}
handfaces=[p for p in arm.data.polygons if sum(shares[i] for i in p.vertices)/len(p.vertices)>.20]
handids={i for p in handfaces for i in p.vertices};assert len(handids)>1500
hands=extract(arm,handids,'Lord_R30_Original_Closed_Hands');hands.hide_render=False;hands.hide_viewport=False;hands.hide_set(False)
arm.hide_render=True;arm.hide_set(True)
caps=bpy.data.objects['Lord_R28_Original_Quaternius_Sleeves'];caps.hide_render=True;caps.hide_set(True)
asset=repo/'art/fire_siphoner/_source/fantasy_scaled_armor/source/model/model/model.dae';assert sha(asset)=='06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f'
inventory=json.loads((repo/'art/fire_siphoner/carry_candidate/scaled_inventory.json').read_text());cs=next(x for x in inventory if x['name']=='Torso')['components']
old=set(bpy.data.objects);bpy.ops.wm.collada_import(filepath=str(asset));imports=[o for o in bpy.data.objects if o not in old];donor=next(o for o in imports if o.name.startswith('Torso'));assert len(donor.data.vertices)==5994
source_frame=Matrix.Translation((0,0,.9))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Diagonal((90,90,90,1))@donor.matrix_world
textures={};texroot=repo/'art/fire_siphoner/_source/fantasy_scaled_armor/textures'
material=bpy.data.materials.new('Lord_R30_NordWar_Scale_Original_PBR_Gold');material.use_nodes=True;nt=material.node_tree;nt.nodes.clear();output=nt.nodes.new('ShaderNodeOutputMaterial');shader=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(shader.outputs['BSDF'],output.inputs['Surface'])
samplers={}
for kind,socket in [('albedo','Base Color'),('metallic','Metallic'),('roughness','Roughness'),('normal','Normal')]:
 p=next(texroot.glob('Armor001_'+kind+'.*'));im=bpy.data.images.load(str(p),check_existing=True)
 if kind!='albedo':im.colorspace_settings.name='Non-Color'
 if not im.packed_file:im.pack()
 t=nt.nodes.new('ShaderNodeTexImage');t.image=im;t.name='Original donor '+kind;samplers[kind]=t;textures[kind]=dict(path=str(p),sha256=sha(p))
 if kind=='normal':
  n=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(t.outputs['Color'],n.inputs['Color']);nt.links.new(n.outputs['Normal'],shader.inputs[socket])
 elif kind!='albedo':nt.links.new(t.outputs['Color'],shader.inputs[socket])
gold=nt.nodes.new('ShaderNodeMixRGB');gold.name='Gold on original metallic map';gold.blend_type='MULTIPLY';gold.inputs[0].default_value=1;gold.inputs[2].default_value=(2.8,1.7,.47,1);nt.links.new(samplers['albedo'].outputs['Color'],gold.inputs[1])
mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(samplers['metallic'].outputs['Color'],mix.inputs[0]);nt.links.new(samplers['albedo'].outputs['Color'],mix.inputs[1]);nt.links.new(gold.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],shader.inputs['Base Color'])
material['R30_source_author']='nordwar';material['R30_license']='CC BY4.0';material['R30_original_maps_retained']=True
def smooth(v):v=max(0,min(1,v));return v*v*(3-2*v)
selections={'l':dict(shoulder=[9,24,30],upper=[12],lower=[7]),'r':dict(shoulder=[10,25,31],upper=[11],lower=[8])}
guides={};created=[]
for side,sel in selections.items():
 sign=1 if side=='l' else -1
 # Geometric fitting guides, NOT donor bones: source is an unrigged A-pose.
 S=Vector((sign*.205,.025,1.465));E=Vector((sign*.305,.020,1.25));W=Vector((sign*.385,-.035,1.005))
 U=rig.data.bones['upperarm_'+side];L=rig.data.bones['lowerarm_'+side]
 Tu,Te,Tw=U.head_local.copy(),L.head_local.copy(),rig.data.bones['hand_'+side].head_local.copy()
 def mapseg(p,a,b,c,d):
  axis=(b-a).normalized();q=p-a;along=q.dot(axis);radial=q-axis*along
  target=(d-c).normalized();rot=axis.rotation_difference(target)
  return c+target*(along*(d-c).length/(b-a).length)+rot@radial*.95
 guides[side]=dict(source_shoulder=list(S),source_elbow=list(E),source_wrist=list(W),target_rest_shoulder=list(Tu),target_rest_elbow=list(Te),target_rest_wrist=list(Tw),radial_scale=.95,note='Approximate geometry-only source A-pose guides. Original Lord rest joints/controls untouched.')
 for role,component_ids in sel.items():
  ids={v for i in component_ids for v in cs[i]['ids']};o=extract(donor,ids,'Lord_R30_Scale_'+role+'_'+side);created.append(o.name)
  assert len(o.data.vertices)>80,(role,len(o.data.vertices))
  for m in list(o.modifiers):o.modifiers.remove(m)
  o.vertex_groups.clear();up=o.vertex_groups.new(name='upperarm_'+side);low=o.vertex_groups.new(name='lowerarm_'+side)
  for v in o.data.vertices:
   p=source_frame@v.co;w=0 if role=='shoulder' else smooth(((p-E).dot((W-E).normalized())+.040)/.080)
   v.co=mapseg(p,S,E,Tu,Te)*(1-w)+mapseg(p,E,W,Te,Tw)*w
   if w<1:up.add([v.index],1-w,'REPLACE')
   if w>0:low.add([v.index],w,'REPLACE')
  o.parent=rig;o.parent_type='OBJECT';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
  mod=o.modifiers.new('R30 actual donor on protected limb skin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
  o.data.materials.clear();o.data.materials.append(material)
  for p in o.data.polygons:p.material_index=0;p.use_smooth=True
  o.hide_render=False;o.hide_viewport=False;o.hide_set(False);o['R30_source_components']=json.dumps(component_ids);o['R30_role']=role+' '+side;o['R30_source_asset_sha256']=sha(asset)
  o.data.update()
for o in imports:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update();source_guard(rig,arm,reset);check_clavicles(rig,profile)
after=signature();changes={}
allowed={'Lord_R26_Original_Quaternius_Arms','Lord_R28_Original_Quaternius_Sleeves'}
for category,values in baseline.items():
 changes[category]=[]
 for name,value in values.items():
  if after[category].get(name)!=value:
   changes[category].append(name)
   assert category=='bindings' and name in allowed,(category,name)
   oldrow=dict(value);newrow=dict(after[category][name])
   for k in ('hide_render','hidden'):oldrow.pop(k);newrow.pop(k)
   assert oldrow==newrow,(name,'More than display visibility changed')
candidate=out/'Lord_R30_Donor_Arms_Prototype.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='PROPOSED DONOR ARMS, MODEL FIT/COVERAGE REVIEW REQUIRED',source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),donor=str(asset),donor_sha256=sha(asset),donor_author='nordwar',donor_license='CC BY4.0',source_url='https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276',new_objects=created+[hands.name],original_hand_subset_vertices=len(hands.data.vertices),original_hand_subset_faces=len(hands.data.polygons),guides=guides,component_selection=selections,textures=textures,protected_source_changes=changes,original_arm_guard=source_guard(rig,arm,reset),clavicle_guard=check_clavicles(rig,profile),limits='Original raw arms/fists/rig/controls/mace and all body/waist/skirt/actions/materials retained. Only original full-arm and giant-cap display hidden. Real donor full arm covering fitted with approximate A-pose geometric guides and elbow blend. Native whole-walk contacts/geometry and multi-angle appearance review pending; not universal anatomy or full model clearance. Cape remains hidden/preserved; no export/install.')
write_evidence(out/'build.json',report);write_evidence(out/'baseline_signature.json',baseline)
print('## Saved donor arms',candidate,flush=True)
