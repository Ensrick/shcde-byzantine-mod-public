"""Inspect a human-authored UAL2 closed hand on the untouched CC0 outfit."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R/'art/shared_humanoid/assets/Male_Peasant.gltf'))
arms=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Male_Peasant_Arms'));rig=next(m.object for m in arms.modifiers if m.type=='ARMATURE')
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(R/'art/shared_humanoid/assets/UAL2_Standard.glb'));imp=set(bpy.data.objects)-before;donor=next(o for o in imp if o.type=='ARMATURE')
act=next(a for a in bpy.data.actions if a.name=='Idle_Shield_Loop');donor.animation_data_create().action=act
if act.slots:donor.animation_data.action_slot=act.slots[0]
bpy.context.scene.frame_set(12)
digits=[b.name for b in rig.pose.bones if b.name.endswith('_l') and b.name.startswith(('index','middle','ring','pinky','thumb'))]
report={'action':act.name,'frame':12,'rest_angle_difference_deg':{},'source_digit_bases':{}}
for name in digits:
 a=donor.data.bones[name].matrix_local.to_quaternion();b=rig.data.bones[name].matrix_local.to_quaternion();theta=float(np.degrees(a.rotation_difference(b).angle));report['rest_angle_difference_deg'][name]=min(theta,360-theta)
 rig.pose.bones[name].matrix_basis=donor.pose.bones[name].matrix_basis.copy();report['source_digit_bases'][name]=list(map(list,donor.pose.bones[name].matrix_basis))
rig.animation_data_clear();bpy.context.view_layer.update()
names={g.index:g.name for g in arms.vertex_groups};ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_l') and names[g.group].startswith(('hand','index','middle','ring','pinky','thumb')))>.5]
group=arms.vertex_groups.new(name='R34_Hand_Diagnostic');group.add(ids,1,'REPLACE');mask=arms.modifiers.new('R34_Diagnostic','MASK');mask.vertex_group=group.name
for ob in bpy.context.scene.objects:
 if ob.type=='MESH':ob.hide_render=ob!=arms
mat=bpy.data.materials.new('R34_Glove_Diagnostic');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.06,.043,.032,1);bs.inputs['Roughness'].default_value=.6
for s in arms.material_slots:s.link='OBJECT';s.material=mat
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,14);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R34_Source_Fist')
center=rig.matrix_world@rig.pose.bones['hand_l'].head
for label,d in [('source_grip_palm',(.9,.3,-.1)),('source_grip_knuckles',(-.9,-.3,-.1))]:
 gk.aim_camera(cam,center,d,.26);gk.render_png(cam,OUT/(label+'.png'),(620,620));print('## source grip',label,flush=True)
(OUT/'source_grip.json').write_text(json.dumps(report,indent=2));print('## digit rest differences',report['rest_angle_difference_deg'],flush=True)
