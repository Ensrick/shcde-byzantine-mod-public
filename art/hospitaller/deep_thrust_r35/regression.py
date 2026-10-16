"""Require actual rejected R34 travel RED and current saved scene GREEN."""
import copy
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *

HERE=Path(__file__).resolve().parent
ROOT=Path('D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project')
OLD=Path('D:/SHCDE_Art_Review/hospitaller-body-thrust-r34-20261015/body_c/inspection_precloth.blend')
OLD_SHA='8afe88ed3c9326825253609f7f136abc72902fc52453cfb6560b4be8aa309ab4'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    script=HERE/'audit_motion.py'
    context=dict(__file__=str(script),__name__='r35_classifier')
    exec(compile(script.read_text().split("template=HERE.parent/")[0],str(script),'exec'),context)
    measure=context['measure']
    old=json.loads((ROOT/'baseline_r34_b.json').read_text())
    assert sha(OLD)==old['candidate_sha256']==OLD_SHA
    old_build=json.loads(OLD.with_name('build.json').read_text())
    before=measure(old['rows'],old_build)
    assert not before['passed'] and not before['prepared'] and not before['deep']
    build=json.loads(args.source.with_name('build.json').read_text())
    audit=json.loads(args.source.with_name('audit_motion.json').read_text())
    assert sha(args.source)==build['candidate_sha256']==audit['candidate_sha256']
    actual=measure(audit['rows'],build)
    assert actual['passed'],actual
    fixtures=[]
    for name in ('no chamber arm travel','body-only extension','flared elbow','folded finish','tilted blade during drive'):
        rows=copy.deepcopy(audit['rows'])
        start=next(row for row in rows if row['frame']==121)
        chamber=next(row for row in rows if row['frame']==build.get('chamber_frame',141))
        contact=next(row for row in rows if row['frame']==build.get('contact_frame',153))
        if name=='no chamber arm travel':
            for field in ('actual_grip_center','blade_tip'):
                chamber[field]=list(Vector(start[field])+Vector(chamber['hip_position'])-Vector(start['hip_position']))
        elif name=='body-only extension':
            for field in ('actual_grip_center','blade_tip'):
                contact[field]=list(Vector(chamber[field])+Vector(contact['hip_position'])-Vector(chamber['hip_position']))
        elif name=='flared elbow':
            contact['arm_chain']['ForeArm']=list(Vector(contact['arm_chain']['Arm'])+Vector(contact['body_right'])*.6)
        elif name=='folded finish':
            contact['anatomy']['signed_flex']=55.
        else:
            middle=next(row for row in rows if row['frame']==(chamber['frame']+contact['frame'])/2)
            middle['blade_axis']=[0.,-.9,math.sqrt(1-.9**2)]
        assert not measure(rows,build)['passed'],name
        fixtures.append(dict(fixture=name,rejected=True,scope='Synthetic classifier rows only, not native pose/contact proof'))
    dump(args.out,dict(candidate_sha256=build['candidate_sha256'],rejected_sha256=OLD_SHA,
        baseline=before,candidate=actual,synthetic_classifier_fixtures=fixtures,
        baseline_audit_sha256=sha(ROOT/'baseline_r34_b.json'),status='PASS actual R34 RED / current native travel GREEN'))
    print('R34 travel RED / current travel GREEN; five classifier negatives rejected',flush=True)


if __name__=='__main__':
    main()
