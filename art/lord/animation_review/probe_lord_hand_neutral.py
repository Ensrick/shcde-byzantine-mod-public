from pathlib import Path
p=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
rig.animation_data.action=None
for n in ARM_NAMES:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
bpy.context.view_layer.update()
for s in 'rl':
 c=calibrate(s);lower=rig.pose.bones['lowerarm_'+s];hand=rig.pose.bones['hand_'+s]
 wrist=bindings.forward_height(rig.matrix_world@hand.head)
 elbow=bindings.forward_height(rig.matrix_world@lower.head)
 d=(wrist-elbow).normalized()
 print('## Original glove neutral diagnostic',json.dumps({'side':s,'forearm_axis':list(d),
       'glove_primary_axis':list(c['D']),'primary_to_forearm_angle_deg':math.degrees(d.angle(c['D'])),
       'wrist_to_palm_angle_deg':math.degrees(d.angle((c['palm']-wrist).normalized())),
       'hand_bone_axis_angle_deg':math.degrees(d.angle((rig.matrix_world.to_3x3()@(hand.tail-hand.head)).normalized())),
       'palm_world_m':list(c['palm']),'wrist_world_m':list(wrist),'elbow_world_m':list(elbow)}),flush=True)
