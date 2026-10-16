"""Saved overhead positive, actual non-overhead control and classifier negatives."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from trajectory import classify


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    audit_path=a.source.with_name('audit_motion.json')
    audit=json.loads(audit_path.read_text())
    assert sha(a.source)==audit['candidate_sha256']
    actual=classify(audit['rows'])
    assert actual['passed'] and audit['status']=='PASS equipped motion',actual
    baseline=Path('D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project/body_t/audit_motion.json')
    old=json.loads(baseline.read_text())
    assert old['candidate_sha256']=='8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54'
    control=classify(old['rows'])
    assert not control['passed'],'A level thrust must not classify as an overhead cut'
    fixtures=[]
    for name in ('blade not raised','blade not descending','no hand descent','nonfinite hand'):
        rows=copy.deepcopy(audit['rows'])
        high=next(row for row in rows if row['frame']==145.)
        hit=next(row for row in rows if row['frame']==161.)
        if name=='blade not raised': high['blade_axis']=[0.,-1.,0.]
        elif name=='blade not descending': hit['blade_axis']=[0.,-1.,0.]
        elif name=='no hand descent': hit['arm_chain']['Hand']=high['arm_chain']['Hand'][:]
        else: hit['arm_chain']['Hand'][2]=float('nan')
        assert not classify(rows)['passed'],name
        fixtures.append(dict(fixture=name,rejected=True,scope='Synthetic classifier only, not native pose/contact proof.'))
    a.out.write_text(json.dumps(dict(candidate_sha256=sha(a.source),audit_sha256=sha(audit_path),
        non_overhead_control_sha256=sha(baseline),control=control,candidate=actual,
        fixtures=fixtures,status='PASS saved overhead / native level-thrust negative control'),indent=2)+'\n')
    print('Saved overhead PASS; native level-thrust control and four classifier negatives rejected')


if __name__=='__main__': main()
