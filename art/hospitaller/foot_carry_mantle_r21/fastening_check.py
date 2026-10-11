"""Paired front-end displacement in native sewn-torso coordinates."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bake=read(a.candidate/'bake.json')
mantle=next(g for g in bake['garments'] if g['role']=='mantle')
anchors=mantle['attachment']
assert all(len(v)>3 for v in anchors['front'].values()) and len(anchors['collar'])>4
records={}
for label,folder in (('baseline',a.baseline),('candidate',a.candidate)):
    raw=np.load(folder/'native_cloth.npz')['mantle']
    assert raw.shape==(bake['end'],mantle['vertices'],3)
    rows=[]
    for f in range(bake['start'],bake['end']+1):
        row=dict(frame=f)
        for role,ids in list(anchors['front'].items())+[('collar',anchors['collar'])]:
            row[role]=float(np.linalg.norm(raw[f-1,ids]-raw[0,ids],axis=1).max())
        rows.append(row)
    records[label]=dict(raw_sha256=sha(folder/'native_cloth.npz'),samples=rows,
        maximum_drift={role:max(row[role] for row in rows) for role in ('right','left','collar')})
red=max(records['baseline']['maximum_drift'].values())>.08
green=max(records['candidate']['maximum_drift'].values())<.03
result=dict(candidate_sha256=bake['candidate_sha256'],anchors=anchors,records=records,
    baseline_expected_failure=red,candidate_attachment_pass=green,threshold=.03,
    limitation='Native vertex coordinates in the sewn torso frame; no claim of global cloth clearance or exact periodic seam.')
a.out.write_text(json.dumps(result,indent=2)+'\n')
assert red and green,result
print('R21 FASTENING RED/GREEN',records['baseline']['maximum_drift'],records['candidate']['maximum_drift'])
