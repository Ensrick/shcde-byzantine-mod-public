"""Read-only hand bind/skinning diagnostic, independent original CC0 mesh."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
source=R/'art/cataphract/review/rider_cleanup_r33/_work/cataphract_rider_cleanup_r33_mounted.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
report={'source':str(source.relative_to(R)),'sha256':c.sha(source),'source_hand_mesh':c.mesh_hash(hand),'hand_basis':c.matrix(rig.pose.bones['hand_l'].matrix_basis),'armature':[]}
for m in hand.modifiers:
 if m.type=='ARMATURE':report['armature'].append({'name':m.name,'preserve_volume':m.use_deform_preserve_volume,'envelopes':m.use_bone_envelopes,'groups':m.use_vertex_groups,'object':m.object.name})
original=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(R/'art/shared_humanoid/assets/Male_Peasant.gltf'));imported=list(set(bpy.data.objects)-original)
ref=next(o for o in imported if o.type=='MESH' and o.name.startswith('Male_Peasant_Arms'));ref_rig=next(m.object for m in ref.modifiers if m.type=='ARMATURE')
report['original_asset_sha256']=c.sha(R/'art/shared_humanoid/assets/Male_Peasant.gltf');report['original_vertices']=len(ref.data.vertices)
report['current_vertices']=len(hand.data.vertices)
if len(ref.data.vertices)==len(hand.data.vertices):report['max_bind_coordinate_difference']=max((a.co-b.co).length for a,b in zip(ref.data.vertices,hand.data.vertices))
report['rest_bones']={name:{'current':c.matrix(rig.data.bones[name].matrix_local),'original':c.matrix(ref_rig.data.bones[name].matrix_local)} for name in ['lowerarm_l','hand_l','index_01_l','middle_01_l','pinky_01_l']}
report['weighted_missing_bones']={g.name:sum(vg.weight for v in hand.data.vertices for vg in v.groups if vg.group==g.index) for g in hand.vertex_groups if g.name not in rig.data.bones}
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,14);rs.setup_lights(cfg,'hoplite-b');cam=gk.ensure_camera('R34_Hand_Diagnostic');bpy.context.scene.render.threads=2
for o in imported:o.hide_render=True
shield=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','variant_board','variant_paint','four_discs','long_kite'])]
for o in shield:o.hide_render=True
center=rig.matrix_world@rig.pose.bones['hand_l'].head
def render(name):
 gk.aim_camera(cam,center,(-.94,.34,-.1),.34);gk.render_png(cam,OUT/(name+'.png'),(660,660));print('## probe render',name,flush=True)
render('r33_left_hand')
arm=next(m for m in hand.modifiers if m.type=='ARMATURE');arm.use_deform_preserve_volume=True;bpy.context.view_layer.update();render('dual_quaternion_left_hand')
arm.use_deform_preserve_volume=False
# Actual original mesh, rigidly placed in the current wrist frame for comparison.
# This is a diagnostic, not a rigged replacement or source edit.
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.hide_render=True
ref.hide_render=False
for m in list(ref.modifiers):ref.modifiers.remove(m)
ref.parent=None;ref.matrix_world=rig.matrix_world@rig.pose.bones['hand_l'].matrix@ref_rig.data.bones['hand_l'].matrix_local.inverted()
vg=ref.vertex_groups.new(name='R34_Original_Left_Hand_Only');names={g.index:g.name for g in ref.vertex_groups};ids=[v.index for v in ref.data.vertices if sum(x.weight for x in v.groups if names[x.group].endswith('_l') and names[x.group].startswith(('hand','index','middle','ring','pinky','thumb')))>.5]
vg.add(ids,1,'REPLACE');mask=ref.modifiers.new('R34_Diagnostic_Selection','MASK');mask.vertex_group=vg.name
for slot in ref.material_slots:slot.link='OBJECT';slot.material=hand.material_slots[0].material
report['original_selected_hand_vertices']=len(ids);render('original_cc0_hand_rest_geometry')
(OUT/'probe.json').write_text(json.dumps(report,indent=2));print('## bind diagnostic',report['original_vertices'],report.get('max_bind_coordinate_difference'),report['weighted_missing_bones'],flush=True)
