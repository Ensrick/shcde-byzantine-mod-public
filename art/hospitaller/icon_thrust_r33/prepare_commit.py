"""Prepare only owned art files and the existing thrust tracking rows."""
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
    summary=(f"R33 {proof['candidate_sha256'][:8]} PROPOSED normal-grip/deep forward body review. "
        f"R32 AUTHOR REJECTED raised/overhand appearance; frozen source a6c5f01f retained. "
        f"Forward hand travel{stroke['forward_distance']:.6f}, reach{stroke['reach_ratio']:.6f}, contact elbow{stroke['contact_flex']:.5f}deg; "
        f"minimum actual blade alignment{stroke['minimum_actual_blade_alignment']:.6f}, hand above shoulder max{stroke['maximum_hand_above_shoulder']:.6f}. "
        f"Actual wrist-line arc{stroke['maximum_wrist_line_error']:.6f}, handle arc{stroke['maximum_actual_handle_lateral_error']:.6f}, "
        f"torso-relative elbow outward{stroke['maximum_elbow_outward_body_relative']:.6f}; not an exact straight ray. "
        f"145 saved native equipped phases, contact failures{len(proof['contact_failures'])}, "
        f"speed{proof['maximum_half_frame_degrees']:.6f}deg/half-frame, mount{proof['maximum_mount_error']:.6g}, "
        f"return{proof['recovery_world_error']:.6g}; original native bounds/fingers/grasp/assets retained. "
        f"Protected raw controls at explicit source clock differ{proof['preservation']['maximum_protected_raw_control_difference']:.6g}; "
        "three native rejection fixtures and all37 phases/six native RGB chronological views/GIF readbacks verified. "
        f"Equipped gate {proof['equipped_state']}; strict ray/style diagnostic {stroke['status']}, "
        f"donor foot{proof['ankle_error']:.8g} against unchanged2e-5. "
        "Author extension/elbow/timing verdict, remaining arc/flare, fresh garments, joins/variants/full bank/export/game OPEN; NOT EXPORTABLE. "
        "art/hospitaller/icon_thrust_r33/checkpoint.json. No runtime/install/game/desktop/Downloads changes.")
    path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old=next(line for line in head(path).splitlines() if line.startswith('| Thrust |'))
    assert 'icon_thrust_r32/checkpoint.json' in old
    new=f"| Thrust | R31/R32 AUTHOR REJECTED, preserved. {summary} | Author normal-grip/deep-thrust and elbow/timing review; exact-ray/style and foot gates, fresh cloth, joins/variants/full bank/game OPEN; NOT EXPORTABLE |"
    anchor='art/hospitaller/icon_thrust_r32/checkpoint.json. No runtime/install/game/desktop/Downloads changes.'
    assert head('PROJECT_WORK_ITEMS.json').count(anchor)==1
    whole=[str(p.relative_to(REPO)).replace('\\','/') for p in HERE.iterdir()
        if p.suffix=='.py' or p.name in ('.gitignore','README.md','checkpoint.json')]
    spec=dict(whole=sorted(whole),rows=[
        dict(path='WORK_LOG.md',after=None,text='2026-10-15 Sol X-ORDERS-03 '+summary),
        dict(path='DESIGN.md',after=None,text='2026-10-15 Hospitaller R33 process: preserving physical grasp does not freeze world palm orientation. Keep the blade/fist mount and original fingers; coordinate the entire shoulder/upper-arm/forearm/hand chain. Independent valid endpoint/IK poses are not a continuous action. Rigid-line Q/R/V graphs fail continuity and remain unpromoted. Native hinge-coordinate interpolation followed by a connected shoulder-socket tuck retains original native bounds and actual grasp. Whole selected body/arm path reverses for withdrawal. Actual saved blade/handle trajectory, contacts, native speed and complete RGB review remain separate from author acceptance; residual arc/style and numerical foot failures are not waived.'),
        dict(path=path,after=None,text='',replace=[[old,new]]),
        dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[anchor,anchor+' '+summary]])])
    (HERE/'commit_final.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_final.txt').write_text('art: review a normal-grip deep Hospitaller thrust\n')
    print(summary)


if __name__=='__main__':
    main()
