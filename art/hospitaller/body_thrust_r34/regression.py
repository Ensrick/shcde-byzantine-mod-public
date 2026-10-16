"""Apply the same movement classifier to hash-bound R33 evidence and new native data."""
import copy
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *

HERE=Path(__file__).resolve().parent
OLD=Path('D:/SHCDE_Art_Review/hospitaller-straight-thrust-r33-20261015/body_w')
OLD_SHA='6a336230c18a5f03d3628b8335214fc58538510f1ebd394b72b231e5aef921f3'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    script=HERE/'audit_motion.py'
    prefix=script.read_text().split("template=HERE.parent/")[0]
    context=dict(__file__=str(script),__name__='r34_movement_classifier')
    exec(compile(prefix,str(script),'exec'),context)
    measure=context['measure']
    assert sha(OLD/'inspection_precloth.blend')==OLD_SHA
    old_build=json.loads((OLD/'build.json').read_text())
    old_audit=json.loads((OLD/'audit_motion.json').read_text())
    assert old_build['candidate_sha256']==old_audit['candidate_sha256']==OLD_SHA
    receipt=json.loads((HERE.parent/'icon_thrust_r33/checkpoint.json').read_text())
    recorded=next(r for r in receipt['evidence'] if Path(r['path'])==OLD/'audit_motion.json')
    assert sha(OLD/'audit_motion.json')==recorded['sha256']
    before=measure(old_audit['rows'],old_build)
    assert not before['passed'] and not before['near_lock'] and not before['low_elbow']
    build=json.loads(a.source.with_name('build.json').read_text())
    audit=json.loads(a.source.with_name('audit_motion.json').read_text())
    assert sha(a.source)==build['candidate_sha256']==audit['candidate_sha256']
    after=measure(audit['rows'],build)
    assert after['passed'],after
    fixtures=[]
    for name in ('folded contact','flared elbow','sideways hand path','backwards extension'):
        rows=copy.deepcopy(audit['rows'])
        final=next(r for r in rows if r['frame']==153)
        middle=next(r for r in rows if r['frame']==147)
        if name=='folded contact':
            final['anatomy']['signed_flex']=55.
        elif name=='flared elbow':
            s=Vector(middle['arm_chain']['Arm'])
            middle['arm_chain']['ForeArm']=list(s+Vector(middle['body_right'])*.6)
        elif name=='sideways hand path':
            middle['arm_chain']['Hand'][0]+=.2
        else:
            middle['anatomy']['signed_flex']=120.
        result=measure(rows,build)
        assert not result['passed'],name
        fixtures.append(dict(fixture=name,rejected=True))
    dump(a.out,dict(candidate_sha256=build['candidate_sha256'],rejected_source_sha256=OLD_SHA,
        baseline=before,candidate=after,synthetic_classifier_fixtures=fixtures,
        status='PASS original R33 movement RED/current saved native movement GREEN',
        scope='R33 actual audit records reused after scene/receipt SHA verification; current audit freshly samples native scene. Synthetic row mutations only test the classifier, not Blender anatomy or contact.'))
    print('R33 RED / R34 movement GREEN; four synthetic classifier rejection cases',flush=True)


if __name__=='__main__':
    main()
