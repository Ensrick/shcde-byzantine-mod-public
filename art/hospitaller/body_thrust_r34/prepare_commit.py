"""Prepare a private-index commit of owned art and exact shared tracking rows."""
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def head(path):
    return subprocess.check_output(['git','show','HEAD:'+path],cwd=REPO,text=True,encoding='utf-8')


def main():
    proof=json.loads((HERE/'checkpoint.json').read_text())
    stroke=proof['straight']
    summary=(f"R34 {proof['candidate_sha256'][:8]} PROPOSED body-guided low-elbow thrust. "
        "R33 W AUTHOR REJECTED; frozen scene6a336230/commit9e03263866 retained. "
        f"Coordinated pelvis/torso/shoulder, explicit flex{stroke['chamber_flex']:.3f}->{stroke['contact_flex']:.3f}deg, "
        f"reach{stroke['reach_ratio']:.6f}, torso-relative outward{stroke['maximum_elbow_outward_body_relative']:.6f}, "
        f"elbow above shoulder{stroke['maximum_elbow_above_shoulder']:.6f}; "
        f"forward{stroke['forward_distance']:.6f}, wrist rail error{stroke['maximum_wrist_line_error']:.6g}, "
        f"actual handle arc{stroke['maximum_actual_handle_lateral_error']:.6f}. "
        f"289 saved native equipped phases, contact failures{len(proof['contact_failures'])}; "
        f"movement {stroke['status']}, equipped {proof['equipped_state']}. "
        f"Conservative half-frame speed{proof['maximum_half_frame_degrees']:.6f}deg, "
        f"mount{proof['maximum_mount_error']:.6g}, ready return{proof['recovery_world_error']:.6g}. "
        f"Protected raw controls{proof['preservation']['maximum_protected_raw_control_difference']:.6g}, "
        f"source foot{proof['preservation']['maximum_source_foot_position_error']:.8g} against unchanged2e-5. "
        "Original native bounds/fingers/physical grasp/assets retained; three actual native rejection fixtures, "
        "R33 movement RED/current GREEN and four classifier-only synthetic negatives verified. "
        "Dense analytic controller replay, diagnostic baked input traces, all37 phases/six native RGB chronological views and GIF readback verified. "
        "Author verdict, fresh garments, complete contact/foot quality, joins/variants/full bank/export/game remain OPEN; NOT EXPORTABLE. "
        "art/hospitaller/body_thrust_r34/checkpoint.json. No runtime/install/game/desktop/Downloads changes.")
    path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old=next(line for line in head(path).splitlines() if line.startswith('| Thrust |'))
    assert 'icon_thrust_r33/checkpoint.json' in old
    new=f"| Thrust | R31/R32/R33 AUTHOR REJECTED, preserved. {summary} | Author body/straight-thrust and elbow/timing review; fresh cloth, surface/foot/joins/variants/full bank/game OPEN; NOT EXPORTABLE |"
    anchor='art/hospitaller/icon_thrust_r33/checkpoint.json. No runtime/install/game/desktop/Downloads changes.'
    assert head('PROJECT_WORK_ITEMS.json').count(anchor)==1
    whole=[str(p.relative_to(REPO)).replace('\\','/') for p in HERE.iterdir()
        if p.suffix=='.py' or p.name in ('.gitignore','README.md','checkpoint.json')]
    spec=dict(whole=sorted(whole),rows=[
        dict(path='WORK_LOG.md',after=None,text='2026-10-15 Sol X-ORDERS-03 '+summary),
        dict(path='DESIGN.md',after=None,text='2026-10-15 Hospitaller R34 process: native valid endpoint poses and independent arm SLERPs did not establish coordinated movement. Couple pelvis/chest heading, shoulder height, monotonic elbow flex, a straight wrist rail and a moving torso-relative pole before solving native rotations. Replay these controls analytically at each dense bake/recovery phase rather than blending raw FK off the control manifold. Preserve actual original grasp/fingers and anatomical limits. Expand saved equipped review across the full recovery clock: B had a brief pommel/hip contact hidden between the older sampling phases; C moves the chamber forward. Baked input empties are diagnostic curves, not live IK. Movement/classifier, native guard/contact, numerical foot targets, RGB review and author acceptance remain separately reported.'),
        dict(path=path,after=None,text='',replace=[[old,new]]),
        dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[anchor,anchor+' '+summary]])])
    (HERE/'commit_final.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_final.txt').write_text('art: guide Hospitaller thrust with coordinated body and low elbow\n')
    print(summary)


if __name__=='__main__':
    main()
