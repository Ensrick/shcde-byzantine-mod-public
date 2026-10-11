"""Same actual-surface complaint test on preserved R18 and proposed R19."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--cloth',type=Path,required=True)
    a=p.parse_args()
    old_path=a.root/'baseline_contacts.json'
    new_path=a.cloth/'contacts.json'
    old,new=read(old_path),read(new_path)
    bake=read(a.cloth/'bake.json')
    motion_path=Path(bake['body_build']).with_name('motion_compare.json')
    motion=read(motion_path)
    assert new['candidate_sha256']==bake['candidate_sha256']==sha(Path(bake['candidate']))
    old_mantle=[r for r in old['rows'] if r['role']=='mantle']
    new_mantle=[r for r in new['rows'] if r['role']=='mantle']
    phases={r['frame'] for r in old_mantle}
    old_right=max(r['visible']['Right'] for r in old_mantle)
    new_right=max(r['visible']['Right'] for r in new_mantle)
    assert old_right>0 and new_right==0
    assert phases<={r['frame'] for r in new_mantle}
    assert motion['exact_gait_core_grips_preserved'] and motion['shield_mean_height_gain']['minimum']>.2
    assert all(motion['upper_arm_excursion_degrees']['candidate'][s]>
               motion['upper_arm_excursion_degrees']['baseline'][s] for s in ('Left','Right'))
    assert bake['wind']==dict(direction=[0,1,.02],strength=6.,noise=0)
    assert not bake['postfilter'] and not bake['postprojection'] and bake['final_live_physics']==0
    report=dict(candidate_sha256=bake['candidate_sha256'],baseline_sha256=old['candidate_sha256'],
        baseline_mantle_right_visible_max=old_right,candidate_mantle_right_visible_max=new_right,
        baseline_expected_failure=True,candidate_sampled_regression_pass=True,
        frames=sorted(r['frame'] for r in new_mantle),shield_height=motion['shield_mean_height_gain'],
        arm_swing=motion['upper_arm_excursion_degrees'],wind=bake['wind'],
        receipts={name:dict(path=str(path),sha256=sha(path)) for name,path in
                  [('baseline',old_path),('contacts',new_path),('motion',motion_path)]},
        limitations=['Sampled triangle crossings, not continuous containment or author approval.',
            'Noisy wind was not the baseline cause: R18 already had enabled strength3/noise0.',
            'Remaining left/body contacts and nonperiodic cape cache are not passed.'])
    (a.cloth/'regression.json').write_text(json.dumps(report,indent=2)+'\n')
    print('R19 COMPLAINT REGRESSION RED',old_right,'GREEN',new_right)


if __name__=='__main__':
    main()
