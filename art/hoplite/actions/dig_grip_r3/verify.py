"""Fresh saved-phase bank preservation plus both real palm/shaft stations."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/verify.py'
code=source.read_text().replace("act.name=='SharedHuman_Dig_R1_Phases'", "act.name=='SharedHuman_Dig_R3_Phases'")
code=code.replace("(REPO/'art/shared_motions/banks/dig_r1.json')", "(REPO/'art/shared_motions/banks/dig_r3.json')")
code=code.replace("(HERE/'baseline_probe.json')", "(HERE.parent/'dig_back_fix_r1/baseline_probe.json')")
code=code.replace("sha(HERE.parent/'b4_dig/dig.json')", "sha(HERE.parent/'dig_back_fix_r2/dig.json')")
code=code.replace("ctx.sole_side={s:np.array(v) for s,v in ctx.sole_side.items()}","ctx.sole_side={s:np.array(v) for s,v in ctx.sole_side.items()}\nimport b2_common as b2,b3_common\ngrip_samples=[];wrist_samples=[]")
code=code.replace("hip,knee,ankle=[mw@rig.pose.bones[n+'_l'].head", "for side,station in d['meta']['grip_stations_m_from_handle_top'].items():\n  palm=mw@rig.pose.bones['hand_'+side].matrix@b2.palm_socket(side);target=bpy.data.objects['B3_Shovel'].matrix_world@Vector((0,0,station));grip_samples.append((palm.translation-target).length*1000);wrist_samples.append(b2.wrist_bend(ctx,side))\n hip,knee,ankle=[mw@rig.pose.bones[n+'_l'].head")
code=code.replace("assert max(pose_err)<2e-6", "assert len(grip_samples)==30 and max(grip_samples)<.02\nassert max(wrist_samples)<30.1\nassert max(pose_err)<2e-6")
code=code.replace("'body_matrix_samples':len(pose_err)","'palm_shaft_samples':len(grip_samples),'palm_shaft_error_max_mm':max(grip_samples),'wrist_bend_deg_max':max(wrist_samples),'body_matrix_samples':len(pose_err)")
code=code.replace('build checked shield/body','contact_check checked actual distal arms/cuirass and shield/body')
exec(compile(code,str(source),'exec'))
