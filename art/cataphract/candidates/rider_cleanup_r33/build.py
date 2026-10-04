"""Scoped rider repair. Original hand geometry retained; inspect without shield."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/rider_cleanup_r33';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
SOURCE=R/'art/cataphract/review/shield_four_discs_r25/_work/cataphract_long_kite_four_discs_r25.blend'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hands=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];helmet=bpy.data.objects['Cataphract_Helmet']
before_mesh={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
before_pose={b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones}
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,20);rs.setup_lights(cfg,'hoplite-b')
bpy.context.scene.render.threads=2;cam=gk.ensure_camera('Rider_Cleanup_R33');views=[]
def render(label,center,direction,size,res=720):
 gk.aim_camera(cam,Vector(center),direction,size);p=OUT/(label+'.png');gk.render_png(cam,p,(res,res));views.append({'label':label,'path':str(p.relative_to(R)),'sha256':c.sha(p)});print('## render',label,flush=True)
shield_names=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','four_discs','long_kite'])]
for name in shield_names:bpy.data.objects[name].hide_render=True
center=rig.matrix_world@rig.pose.bones['hand_l'].head
render('hand_before',center,(-.94,.34,-.1),.36)
mask=next(m for m in hands.modifiers if m.type=='MASK');vg=hands.vertex_groups[mask.vertex_group]
names={g.index:g.name for g in hands.vertex_groups};added=[]
for v in hands.data.vertices:
 if any(g.weight>.02 and names[g.group].endswith('_l') and names[g.group].startswith(('hand','index','middle','ring','pinky','thumb','lowerarm')) for g in v.groups):
  old=next((g.weight for g in v.groups if g.group==vg.index),0.)
  if old<1:added.append(v.index)
vg.add(added,1.,'REPLACE');bpy.context.view_layer.update()
render('hand_mask_repaired',center,(-.94,.34,-.1),.36)
# Source mesh is already a sculpted closed hand. Remove inherited digit offsets,
# rather than reshaping fingers or moving the palm/wrist away from the forearm.
digits=[b for b in rig.pose.bones if b.name.endswith('_l') and b.name.startswith(('index','middle','ring','pinky','thumb'))]
for b in digits:b.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
render('hand_native_fist',center,(-.94,.34,-.1),.36)
render('hand_native_fist_inner',center,(.85,.45,-.1),.36)
for name in shield_names:bpy.data.objects[name].hide_render=False
neck=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.04))
render('helmet_collar_before',neck,(0,.99,-.12),.65)
bpy.data.objects['Byzantine_Mail_Gorget'].hide_render=True
bpy.data.objects['Byzantine_Mail_Gorget'].hide_viewport=True
for slot in helmet.material_slots:
 mat=slot.material.copy();mat.name=slot.material.name+'_Worn_Steel_R33';slot.material=mat
 nt=mat.node_tree;n=nt.nodes;links=nt.links;bs=n.get('Principled BSDF')
 # Preserve native UV albedo and normal-map detail; add worn steel modulation.
 old=bs.inputs['Base Color'].links[0].from_socket
 tex=n.new('ShaderNodeTexCoord');tex.name='R33_Surface_Coordinates'
 noise=n.new('ShaderNodeTexNoise');noise.name='R33_Steel_Mottle';noise.inputs['Scale'].default_value=38;noise.inputs['Detail'].default_value=3;noise.inputs['Roughness'].default_value=.65
 links.new(tex.outputs['Object'],noise.inputs['Vector'])
 ramp=n.new('ShaderNodeValToRGB');ramp.name='R33_Worn_Steel_Tone'
 ramp.color_ramp.elements[0].color=(.38,.36,.35,1);ramp.color_ramp.elements[1].color=(.72,.70,.68,1)
 links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
 multiply=n.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1.;multiply.name='R33_Keep_Native_Texture'
 links.new(old,multiply.inputs[1]);links.new(ramp.outputs['Color'],multiply.inputs[2]);links.new(multiply.outputs[0],bs.inputs['Base Color'])
 rough=n.new('ShaderNodeMapRange');rough.name='R33_Steel_Roughness';rough.inputs['To Min'].default_value=.32;rough.inputs['To Max'].default_value=.52
 links.new(noise.outputs['Fac'],rough.inputs['Value']);links.new(rough.outputs['Result'],bs.inputs['Roughness'])
 bump=n.new('ShaderNodeBump');bump.name='R33_Subtle_Surface_Wear';bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.001
 links.new(noise.outputs['Fac'],bump.inputs['Height'])
 if bs.inputs['Normal'].links:links.new(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
 links.new(bump.outputs['Normal'],bs.inputs['Normal']);bs.inputs['Metallic'].default_value=.86
render('helmet_collar_after',neck,(0,.99,-.12),.65)
render('helmet_collar_after_quarter',neck,(-.75,.66,-.12),.75)
work=OUT/'_work';work.mkdir(exist_ok=True)
candidate=work/'cataphract_rider_cleanup_r33.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt={'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'candidate':str(candidate.relative_to(R)),'candidate_sha256':c.sha(candidate),'added_mask_vertices':added,'reset_digit_bases':[b.name for b in digits],'mesh_changes':[name for name,v in before_mesh.items() if c.mesh_hash(bpy.data.objects[name])!=v],'pose_changes':[name for name,v in before_pose.items() if c.matrix(rig.pose.bones[name].matrix_basis)!=v],'views':views,'scope':'Shield-hand surface mask, native digit rest pose, hidden rectangular mail gorget, local helmet materials. Candidate static only; requires author visual review. No game export.'}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2));print('## candidate saved',flush=True)
