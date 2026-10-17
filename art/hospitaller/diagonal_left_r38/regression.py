"""Saved diagonal classification, approved-overhead negative control and negatives."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from diagonal_measure import classify

def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
audit_path=a.source.with_name('audit_motion.json')
audit=json.loads(audit_path.read_text())
assert sha(a.source)==audit['candidate_sha256'] and audit['status']=='PASS equipped motion'
candidate=classify(audit['rows'])
assert candidate['passed'],candidate
control_path=Path('D:/CodexArtProjects/hospitaller-whole-arm-r37/body_b/audit_motion.json')
control=json.loads(control_path.read_text())
assert control['candidate_sha256']=='f596a2ea81711d9c3f8cdf9972c49b54d89f7b0ccc5bb0aac01edd44261debb1'
before=classify(control['rows'])
assert not before['passed'],'An approved vertical overhead is not the new opposite diagonal'
failed_path=Path('D:/CodexArtProjects/hospitaller-diagonal-left-r38/body_b/audit_motion.json')
failed=json.loads(failed_path.read_text())
assert failed['candidate_sha256']=='4442068f3709009c4d54a628d8fdfd8e08896bfc8c903b193f4a1391c48ae210'
assert failed['status']=='FAIL equipped motion' and len(failed['failures'])==13
assert all(row['right_arm_helmet']>0 for row in failed['failures'])
assert not audit['failures']
fixtures=[]
for name in ('vertical blade plane','humerus stationary','no cross-body travel','no descending follow-through'):
    rows=copy.deepcopy(audit['rows'])
    high=next(row for row in rows if row['frame']==145.)
    hit=next(row for row in rows if row['frame']==161.)
    if name=='vertical blade plane': high['blade_axis'][0]=0.
    elif name=='humerus stationary':
        delta=[b-a for a,b in zip(high['arm_chain']['Arm'],high['arm_chain']['ForeArm'])]
        hit['arm_chain']['ForeArm']=[a+b for a,b in zip(hit['arm_chain']['Arm'],delta)]
    elif name=='no cross-body travel': hit['arm_chain']['Hand'][0]=high['arm_chain']['Hand'][0]
    else: hit['arm_chain']['Hand'][2]=high['arm_chain']['Hand'][2]
    assert not classify(rows)['passed'],name
    fixtures.append(dict(fixture=name,rejected=True,scope='Synthetic classifier rows, not native motion/contact evidence.'))
a.out.write_text(json.dumps(dict(candidate_sha256=sha(a.source),audit_sha256=sha(audit_path),candidate=candidate,
    overhead_control_sha256=sha(control_path),overhead_control=before,fixtures=fixtures,
    failed_contact_audit_sha256=sha(failed_path),failed_contact_candidate_sha256=failed['candidate_sha256'],
    failed_contact_frames=13,current_contact_frames=0,
    status='PASS saved diagonal, actual B contact RED/current GREEN and vertical-overhead negative control'),indent=2)+'\n')
print('PASS saved diagonal; actual B contact RED/current GREEN, overhead control and four classifier negatives')
