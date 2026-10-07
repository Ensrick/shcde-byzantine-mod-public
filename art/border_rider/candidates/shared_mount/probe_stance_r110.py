"""R110 probe only: elbow contacts of the R34 stance under the current stack.

Run on the uniform-scale Spearman candidate (as the capture). Reports the
check() elbow block for the stance over idle frame 0 (the frame R34 was built
on) and idle frame 16 (the stationary-shot lower body). No files written
except review/cape_stance_r110/stance_probe.json.
"""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import stance_upright_r110 as stance
prior=stance.prior
OUT=HERE.parents[1]/'review/cape_stance_r110'

def main():
    s=stance.setup();rows={}
    up=stance.upper(s,0)
    for index in (0,16):
        low=prior.r28.synchronize_seat(s['stage'],s['idle'][index])
        f,carry=prior.combine(s,up,low);bow,fitting=prior.apply(s,f)
        result=prior.check(s,up,low,f,carry,bow,fitting)
        rows[index]=dict(failures=result['failures'],elbow_contacts=result['elbow_contacts'],shield_contacts=result['shield_contacts'])
        print('## R110 idle',index,result['failures'],json.dumps(result['elbow_contacts'])[:600],flush=True)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'stance_probe.json').write_text(json.dumps(rows,indent=2,default=str),encoding='utf-8')

if __name__=='__main__':main()
