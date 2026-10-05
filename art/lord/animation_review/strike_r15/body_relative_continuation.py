"""Isolated body-relative guide: the trunk participates in the mace arc.

Compared with the rejected world-axis guide, the torso's actual change carries
the hand guide and weapon plane. Arm/grip/contact safeguards are still required.
"""
from pathlib import Path
p=Path(__file__).with_name('continuation_probe.py');code=p.read_text()
code=code.replace("source_mid=(sourcepalms['l']+sourcepalms['r'])*.5", """source_mid=(sourcepalms['l']+sourcepalms['r'])*.5
source_body_q=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()
source_anchor=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
source_pivot_vector=sourcepalms['l']-source_anchor
source_swing_axis=Vector(data['frames'][0]['arms']['l']['body_frame']['out']).normalized()
""")
start=code.index(' progress=smooth((f-8)/36);angle=')
end=code.index(' if f<=8:',start)
code=code[:start]+""" phase=float(keyed(f,[(0,0),(8,0),(19,.60),(34,.95),(44,1)]))
 angle=float(keyed(f,[(0,0),(8,0),(19,70),(34,140),(44,180)]))
 body_q=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion();body_delta=body_q@source_body_q.inverted()
 q=body_delta@Quaternion(source_swing_axis,math.radians(angle))
 anchor=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
 relative_pivot=source_pivot_vector.lerp(Vector((.02,-.32,-.06)),phase)
 pivot=anchor+body_delta@relative_pivot
 goal=q.to_matrix().to_4x4()@sourceW;goal.translation=pivot-goal.to_3x3()@sockets['l']
 goal_mid=np.array((goal@sockets['l']+goal@sockets['r'])*.5);goal_axis=np.array((goal@sockets['r']-goal@sockets['l']).normalized())
 goal_width={s:q@sourcewidth[s] for s in 'lr'}
"""+code[end:]
code=code.replace('Lord_R15_Continuation_Probe','Lord_R15_Body_Relative_Continuation_Probe').replace('continuation_report.json','body_relative_continuation_report.json')
exec(compile(code,str(p),'exec'))
