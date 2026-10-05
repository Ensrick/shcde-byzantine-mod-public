"""Fresh native loop endpoint and between-cycle sample checks for R83."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_rear_right_r83 as edit
def main():
    s=edit.setup();frames=[];checks=[]
    for t in (0,1/edit.FPS,4-1/edit.FPS,4,4+1/edit.FPS):
        up=edit.upper(s,t%4 if t>4 else t);low=edit.lower(s,t);f,carry=edit.combine(s,up,low)
        bow,fit=edit.apply(s,f);r=edit.check(s,up,low,f,carry,bow,fit);r['timeline_s']=t
        frames.append(f);checks.append(r)
    first,last=frames[0],frames[3]
    loop=max(float(np.abs(np.array(first['pose'].m[n])-np.array(last['pose'].m[n])).max()) for n in first['pose'].order)
    horse=max(float(np.abs(np.array(first['hp'][n])-np.array(last['hp'][n])).max()) for n in first['hp'])
    weapon=max(float(np.abs(np.array(first[n])-np.array(last[n])).max()) for n in ('bow_m','spear'))
    near=[edit.c.short_delta(frames[a]['pose'].m[n].to_quaternion(),frames[b]['pose'].m[n].to_quaternion()) for a,b in ((2,3),(3,4)) for n in ('pelvis','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')]
    report=dict(checks=checks,loop_pose_error=loop,loop_horse_error=horse,loop_weapon_error=weapon,max_near_seam_step_deg=max(near),
        source_hashes={str(Path(__file__)):edit.base.sha(Path(__file__)),str(Path(edit.__file__)):edit.base.sha(Path(edit.__file__))},author_review='pending',installed=False)
    (edit.OUT/'loop_probe.json').write_text(json.dumps(report,indent=2));print('## R83 loop',loop,horse,weapon,max(near),flush=True)
    assert not any(r['failures'] for r in checks)
    assert max(loop,horse,weapon)<5e-6 and max(near)<=22
if __name__=='__main__':main()
