"""Return the lower fist toward the blade; original body/RH stay fixed.

Positive shovel local Z points toward the blade. The earlier downward-fit
probe tested negative Z only, which instead moved this hand toward the top.
Preserves native physical caps, original fist, and discrete wood contacts.
"""
from pathlib import Path
H=Path(__file__).resolve().parent
src=(H/'probe_chest_workspace.py').read_text(encoding='utf-8')
src=src.replace("right_contact=Matrix(K['hand_rel']['r'])", "right_contact=tool.inverted()@world['hand_r']")
src=src.replace("for delta_roll,yaw in itertools.product([-32.5,-17.5,-47.5],[0,10,-10,20,-20,30,-30]):", "for turn,slide in itertools.product([-45,-90,0],[.03,.06,.09,.12,.15,.18]):\n    delta_roll,yaw=0,0")
src=src.replace("hands={'r':trial_tool@right_contact,'l':trial_tool@left_contact}", "contact=Matrix.Rotation(math.radians(turn),4,'Z')@left_contact\n    contact.translation.z+=slide\n    hands={'r':trial_tool@right_contact,'l':trial_tool@contact}")
src=src.replace("row={'chest_yaw_deg':yaw,", "row={'left_octant_deg':turn,'left_return_toward_blade_m':slide,'chest_yaw_deg':yaw,")
src=src.replace("chest_tool_roll_neutral_workspace_probe.json", "left_return_probe.json")
src=src.replace("if clean:\n            row['basis']=basis(); row['tool_world']=[list(r) for r in trial_tool]; winners.append(row)", "if clean:\n            row['basis']=basis(); row['tool_world']=[list(r) for r in trial_tool]; winners.append(row)\n            saved=H/'out/left_return_candidate.blend'\n            assert not saved.exists()\n            bpy.context.preferences.filepaths.save_version=0\n            bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)\n            row['saved_scene']=g._receipt(saved)")
exec(compile(src, str(Path(__file__)), 'exec'))
