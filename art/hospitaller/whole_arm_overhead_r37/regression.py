"""Require actual rejected R36 contribution RED and new saved action GREEN."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from measure import measure


def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    baseline=Path('D:/CodexArtProjects/hospitaller-overhead-r36/body_c/audit_motion.json')
    old=json.loads(baseline.read_text())
    assert old['candidate_sha256']=='d21e789dd89a21903bf5c61db18abca4d7baf968f162e4043c03dc1b7f68cf0b'
    before=measure(old['rows'])
    assert not before['passed'],before
    result=dict(rejected_sha256=old['candidate_sha256'],baseline_audit_sha256=sha(baseline),baseline=before,
        status='PASS reproduced R36 whole-arm contribution RED')
    if a.source:
        audit_path=a.source.with_name('audit_motion.json')
        audit=json.loads(audit_path.read_text())
        assert sha(a.source)==audit['candidate_sha256'] and audit['status']=='PASS equipped motion'
        actual=measure(audit['rows'])
        assert actual['passed'],actual
        fixtures=[]
        for name in ('humerus stationary','high elbow finish','small blade arc'):
            rows=copy.deepcopy(audit['rows'])
            high=next(row for row in rows if row['frame']==145.)
            hit=next(row for row in rows if row['frame']==161.)
            if name=='humerus stationary':
                delta=[b-a for a,b in zip(high['arm_chain']['Arm'],high['arm_chain']['ForeArm'])]
                for row in rows:
                    if 145<=row['frame']<=161:
                        row['arm_chain']['ForeArm']=[a+b for a,b in zip(row['arm_chain']['Arm'],delta)]
            elif name=='high elbow finish': hit['arm_chain']['ForeArm'][2]=hit['arm_chain']['Arm'][2]
            else: hit['blade_axis']=high['blade_axis'][:]
            assert not measure(rows)['passed'],name
            fixtures.append(dict(fixture=name,rejected=True,scope='Synthetic classifier only, not native animation proof.'))
        result.update(candidate_sha256=sha(a.source),candidate=actual,fixtures=fixtures,
            status='PASS actual R36 RED / saved R37 whole-arm contribution GREEN')
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],before,flush=True)


if __name__=='__main__': main()
