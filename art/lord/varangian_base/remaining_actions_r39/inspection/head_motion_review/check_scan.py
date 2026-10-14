"""Scoped temporal regression against actual rejected and corrected observations."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
SOURCE = '302f133c65212456fbdd84064315d327b2aa9edd2430d3c8e0f727d538e1b050'
OLD = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/audit_v7/SAVED_AUDIT.json')
def reversals(values, threshold=.5):
    direction = 0; extreme = values[0]; count = 0
    for value in values[1:]:
        if not direction:
            if abs(value-extreme)>=threshold:
                direction = 1 if value>extreme else -1; extreme=value
        elif direction>0:
            if value>extreme: extreme=value
            elif extreme-value>=threshold: direction=-1;extreme=value;count+=1
        else:
            if value<extreme: extreme=value
            elif value-extreme>=threshold: direction=1;extreme=value;count+=1
    return count
def summary(rows):
    values=[r['head_yaw_deg'] for r in rows]
    rates=[abs(b['head_yaw_deg']-a['head_yaw_deg'])*60./(b['frame']-a['frame']) for a,b in zip(rows,rows[1:])]
    return dict(samples=len(rows),maximum_yaw_speed_deg_per_second=max(rates),
        significant_direction_reversals=reversals(values),maximum_yaw_deg=max(values),minimum_yaw_deg=min(values))
def baseline():
    original=json.loads(OLD.read_text(encoding='utf-8'))
    assert original['candidate_sha256']==SOURCE and len(original['records'])==271
    base=np.asarray(original['records'][0]['head_world'])[:3,:3];rows=[]
    for row in original['records']:
        delta=np.asarray(row['head_world'])[:3,:3]@np.linalg.inv(base)
        rows.append(dict(frame=row['frame'],head_yaw_deg=float(np.degrees(np.arctan2(delta[1,0],delta[0,0])))))
    result=summary(rows)
    assert result['maximum_yaw_speed_deg_per_second']>24 and result['significant_direction_reversals']>2, 'Old actual rejected path did not fail the scoped contract'
    return dict(status='RED actual rejected V6 motion fails slow scan contract',path=str(OLD),sha256=sha(OLD),actor_sha256=SOURCE,**result)
def main():
    p=argparse.ArgumentParser();p.add_argument('--result',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    receipt=dict(contract='Slow inspection only: <=24deg/s actual saved head yaw, two significant reversals, two0.5s pauses, exact recovery. Not universal anatomy or artistic approval.',baseline=baseline())
    if a.result:
        data=json.loads(a.result.read_text(encoding='utf-8'));rows=data['rows']
        assert data['source_sha256']==SOURCE and len(rows)==571 and data['fps']==60 and data['frames']==[0,285]
        assert sha(data['candidate'])==data['candidate_sha256']
        verdict=summary(rows)
        assert verdict['maximum_yaw_speed_deg_per_second']<=24 and verdict['significant_direction_reversals']==2
        assert abs(rows[-1]['head_yaw_deg']-rows[0]['head_yaw_deg'])<.0001
        for lo,hi,sign in ((0,75,1),(105,195,-1),(225,285,1)):
            values=[r['head_yaw_deg'] for r in rows if lo<=r['frame']<=hi]
            assert min(sign*(b-a) for a,b in zip(values,values[1:]))>-.0001
        for lo,hi in ((75,105),(195,225)):
            values=[r['head_yaw_deg'] for r in rows if lo<=r['frame']<=hi]
            assert len(values)==61 and max(values)-min(values)<.0001
        receipt['candidate']=dict(status='GREEN actual saved571 slow scan passes scoped temporal contract; pixels/cape/author verdict separate',result_path=str(a.result),result_sha256=sha(a.result),candidate_sha256=data['candidate_sha256'],**verdict)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
