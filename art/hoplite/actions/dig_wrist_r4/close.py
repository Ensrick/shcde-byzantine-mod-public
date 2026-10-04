"""Matched complete wrist closeups in actual production materials."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
src=HERE.parent/'dig_back_fix_r1/render.py'
code=src.read_text().split('# Save a full independently playable phase bank')[0]
code=code.replace("'b4_dig/dig.json' if variant=='before' else 'dig_back_fix_r1/dig.json'","'dig_grip_r3/dig.json' if variant=='before' else 'dig_wrist_r4/dig.json'").replace("'Hoplite_B4_Dig_Phases' if variant=='before' else 'SharedHuman_Dig_R1_Phases'","'SharedHuman_Dig_R3_Phases' if variant=='before' else 'SharedHuman_Dig_R4_Phases'")
code=code.replace("out=HERE/'out/review'","out=HERE/'out/close'").replace("for variant in ('before','candidate'):","for variant in ('before','candidate'):")
start=code.index(" for view,(facing,offset)");end=code.index("  for phase,pose in poses.items():",start)
code=code[:start]+" for view,(facing,offset) in {'front':(3,Vector((0,-5,1))), 'side':(1,Vector((0,-5,.5)))}.items():\n  ctx.turntable.rotation_euler.z=b1.facing_turn(facing)\n"+code[end:]
code=code.replace("b1.apply_pose(ctx,pose);extra(phase)","b1.apply_pose(ctx,pose);extra(phase)\n   focus=ctx.rig.matrix_world@ctx.rig.pose.bones['hand_r'].head;cam.location=focus+offset;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.90")
code=code.replace('resolution_x=384','resolution_x=512').replace('resolution_y=384','resolution_y=512').replace("12 if passname=='beauty' else 2","4 if passname=='beauty' else 1")
exec(compile(code,str(src),'exec'))
