"""Prepare row-owned ledger changes from the actual verified art receipt."""
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def head(path):
    return subprocess.check_output(['git','show','HEAD:'+path],cwd=REPO,text=True,encoding='utf-8')


def main():
    proof=json.loads((HERE/'checkpoint.json').read_text())
    x=proof['candidate_extension']
    name=proof['candidate_sha256'][:8]
    blade='PASS' if x['minimum_drive_blade_forward_dot']>.8 else 'FAIL'
    metrics=(f"peak elbow{x['flex_degrees']:.5f}deg versus rejected R31{proof['baseline_flex_degrees']:.2f}, "
        f"reach{x['reach_ratio']:.6f}, elbow below hand{x['elbow_below_hand']:.6f}/drive outward max{x['maximum_drive_outward']:.6f}, "
        f"full-drive forward blade min{x['minimum_drive_blade_forward_dot']:.6f} {blade}. "
        f"145 actual saved native phases: scoped equipment/upper-forearm torso contacts0, "
        f"speed{proof['maximum_half_frame_degrees']:.6f}deg/half-frame, mount{proof['maximum_mount_error']:.6g}, "
        f"return{proof['recovery_world_error']:.6g}; original native bounds/fingers/grasp/assets protected. "
        f"Original C body controls at the documented clock differ{proof['maximum_protected_raw_control_difference']:.6g}; "
        "3 native rejection fixtures and37 phases/six native RGB chronological views/GIF hash-duration readbacks verified.")
    pending=(f"Complete equipped gate FAIL donor foot{proof['ankle_error']:.8g} above unchanged2e-5; "
        "author motion/wrist/timing, blade refinement, fresh cloak/mantle, common-ready joins, other fits/full bank/export/game OPEN. NOT EXPORTABLE.")
    summary=f"R32 {name} PROPOSED elbow/extension body trial. {metrics} {pending} art/hospitaller/icon_thrust_r32/checkpoint.json. No runtime/install/game/desktop/Downloads changes."
    path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old=next(line for line in head(path).splitlines() if line.startswith('| Thrust |'))
    assert 'icon_thrust_r31/checkpoint.json' in old
    row=f"| Thrust | R31 AUTHOR REJECTED folded/sideways elbow, preserved. {summary} | Author motion/wrist-comfort/timing verdict; blade path, numerical foot gate, fresh cloth, joins/variants/full bank/game OPEN; NOT EXPORTABLE |"
    anchor='art/hospitaller/icon_thrust_r31/checkpoint.json. No R26/alert/runtime/install/game/desktop/Downloads changes.'
    assert head('PROJECT_WORK_ITEMS.json').count(anchor)==1
    whole=[str(p.relative_to(REPO)).replace('\\','/') for p in HERE.iterdir()
        if p.suffix=='.py' or p.name in ('.gitignore','README.md','checkpoint.json')]
    spec=dict(whole=sorted(whole),rows=[
        dict(path='WORK_LOG.md',after=None,text='2026-10-15 Sol X-ORDERS-03 '+summary),
        dict(path='DESIGN.md',after=None,text='2026-10-15 Hospitaller R32: fix actual native upper-arm/elbow/forearm chain, not hand-path metrics alone. Original physical fist/weapon grip and native joint limits retained; bounded wrist/forearm rotation is animation, not a remount. Low-elbow chamber and full arm extension are checked separately from blade direction through the entire drive. Failed sources/trials remain preserved; no human motion approval or export from numerical checks. '+proof['whole_body_timing_scope']),
        dict(path=path,after=None,text='',replace=[[old,row]]),
        dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[anchor,anchor+' R31 AUTHOR REJECTED. '+summary]])])
    (HERE/'commit_final.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_final.txt').write_text('art: review Hospitaller full-arm thrust with a lower elbow\n')
    print(summary)


if __name__=='__main__':
    main()
