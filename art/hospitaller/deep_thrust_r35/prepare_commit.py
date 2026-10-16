"""Commit only owned new artifacts and exact existing thrust tracking rows."""
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def head(path):
    return subprocess.check_output(['git','show','HEAD:'+path],cwd=REPO,text=True,encoding='utf-8')


def main():
    proof=json.loads((HERE/'checkpoint.json').read_text())
    movement=proof['movement']
    summary=(f"R35 {proof['candidate_sha256'][:8]} PROPOSED deep-chamber thrust. "
        "R34 AUTHOR REJECTED short windup/travel, fa38de46d3/8afe88ed preserved. "
        f"Actual handle draw-back{movement['actual_grip_drawback_world']:.6f} world/{movement['actual_grip_drawback_relative_hips']:.6f} hip-relative; "
        f"actual tip draw-back{movement['actual_tip_drawback_world']:.6f}; "
        f"drive handle{movement['actual_grip_forward_world']:.6f} world/{movement['actual_grip_forward_relative_hips']:.6f} hip-relative, "
        f"tip{movement['actual_tip_forward_world']:.6f}. "
        f"Elbow{movement['chamber_flex']:.3f}->{movement['contact_flex']:.3f}deg, "
        f"outward{movement['maximum_elbow_outward_body_relative']:.6f}, reach{movement['reach_ratio']:.6f}. "
        f"289 saved equipped samples, contact failures{len(proof['contact_failures'])}; "
        f"movement {movement['status']}, equipped {proof['equipped_state']}. "
        f"Original grasp/fingers/anatomy/assets retained; mount{proof['maximum_mount_error']:.6g}, ready return{proof['ready_return_error']:.6g}. "
        f"Explicit retimed source-foot error{proof['protection']['maximum_source_foot_position_error']:.8g}; "
        f"earlier donor-target error{proof['donor_foot_error']:.8g} against unchanged2e-5. "
        "Reproduced native R34 travel RED/current GREEN; three native negatives and five classifier-only fixtures checked. "
        "Moving directional elbow guide is a soft preference, not a loosened anatomical constraint; full native step/low-elbow guards stay hard. "
        "All37 phases/six native RGB chronological views, same-camera fixed-crop comparison and GIF readbacks reviewed. "
        "Author verdict, fresh cloth/joins/variants/full bank/export/game remain OPEN; NOT EXPORTABLE. "
        "art/hospitaller/deep_thrust_r35/checkpoint.json. No runtime/install/game/desktop/Downloads changes.")
    path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old=next(line for line in head(path).splitlines() if line.startswith('| Thrust |'))
    assert 'body_thrust_r34/checkpoint.json' in old
    new=f"| Thrust | R31/R32/R33/R34 AUTHOR REJECTED, preserved. {summary} | Author preparation/blade travel/body/elbow/timing review; fresh garments, foot/surface/joins/variants/full bank/game OPEN; NOT EXPORTABLE |"
    anchor='art/hospitaller/body_thrust_r34/checkpoint.json. No runtime/install/game/desktop/Downloads changes.'
    assert head('PROJECT_WORK_ITEMS.json').count(anchor)==1
    whole=[str(path.relative_to(REPO)).replace('\\','/') for path in HERE.iterdir()
        if path.suffix in ('.py','.ps1') or path.name in ('.gitignore','README.md','checkpoint.json')]
    spec=dict(whole=sorted(whole),rows=[
        dict(path='WORK_LOG.md',after=None,text='2026-10-16 Sol X-ORDERS-03 '+summary),
        dict(path='DESIGN.md',after=None,text='2026-10-16 Hospitaller R35 lesson: a near-straight finish and forward world travel did not establish a prepared thrust. R34 actual sword tip moved forward during windup; the classifier omitted preparation and hip-relative travel. Require actual evaluated handle/tip draw-back and drive independent of the step. Turn the sword-side shoulder rearward, hold the forward step until the drive and replay the entire body/arm/foot controller on its explicit donor clock. A preferred pole direction is not an anatomical bound: retain native limits and full path/low-elbow guards while reporting guide deviation honestly. Actual native geometry, classifier negatives, native guard mutations, complete RGB comparison and author acceptance remain distinct.'),
        dict(path=path,after=None,text='',replace=[[old,new]]),
        dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[anchor,anchor+' '+summary]])])
    (HERE/'commit_final.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_final.txt').write_text('art: restore deep sword preparation and thrust travel\n')
    print(summary)


if __name__=='__main__':
    main()
