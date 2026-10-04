"""Correct the actual 112-degree backwards wrist using original anatomy."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
bpy.ops.wm.open_mainfile(filepath=str(OUT/'_work/cataphract_source_fist_r34.blend'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];lo=rig.pose.bones['lowerarm_l'];hand=rig.pose.bones['hand_l'];wrist=hand.head.copy();old=hand.matrix.copy()
probe=json.loads((OUT/'probe.json').read_text());a=Matrix(probe['rest_bones']['lowerarm_l']['original']);b=Matrix(probe['rest_bones']['hand_l']['original'])
relative=a.to_3x3().inverted()@b.to_3x3()
rotation=lo.matrix.to_3x3()@relative
hand.matrix=Matrix.Translation(wrist)@rotation.to_4x4();bpy.context.view_layer.update()
angle=lambda:math.degrees((lo.tail-lo.head).angle(hand.tail-hand.head))
assert (hand.head-wrist).length<1e-6
assert angle()<5,angle()
dest=OUT/'_work/cataphract_anatomical_wrist_r34.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,18);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R34_Neutral_Wrist')
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','variant_board','variant_paint','four_discs','long_kite']):o.hide_render=True
center=rig.matrix_world@((hand.head+hand.tail)*.5)
for label,d in [('neutral_front',(0,1,-.1)),('neutral_outer',(-.94,.34,-.1)),('neutral_inner',(.85,.45,-.1))]:
 gk.aim_camera(cam,center,d,.37);gk.render_png(cam,OUT/(label+'.png'),(720,720));print('## wrist view',label,flush=True)
report={'old_forearm_to_hand_axis_deg':math.degrees((lo.tail-lo.head).angle(old.to_3x3().col[1])),'new_forearm_to_hand_axis_deg':angle(),'wrist_anchor_error_m':(hand.head-wrist).length,'original_anatomical_relative_frame':c.matrix(relative),'new_hand_basis':c.matrix(hand.matrix_basis),'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'scope':'Restored original CC0 neutral wrist alignment; shoulder/elbow and palm origin fixed, restored fist rigid to palm. Shield hidden only in diagnostics. Pending visual review.'}
(OUT/'neutral_wrist.json').write_text(json.dumps(report,indent=2));print('## wrist alignment',report,flush=True)
