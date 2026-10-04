"""All native phases, including recovery; no rendering or installation."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_directions_r68 as edit

def main():
    s=edit.source.setup();rows=json.loads((edit.c.OUT/'fit_probe.json').read_text());checks=[]
    edit.OUT.mkdir(parents=True,exist_ok=True)
    for i in [19,20,12,13,14,15,16,17,21,22,23,24,25,*range(12),*range(26,32),18]:
        f,_=edit.source.apply(s,i,rows)
        for name,degrees in edit.AIMS:
            new,r=edit.apply(s,f,degrees);r.update(phase=i+1,aim=name)
            checks.append(r)
            fails=[]
            if max(r['arm_target_error_m'].values())>.001:fails.append('reach')
            if max(r['shield_contacts'].values()):fails.append('shield')
            if any(r['elbow_contacts'][side]['elbow_torso_pairs'] or r['elbow_contacts'][side]['elbow_capsule_clearance_m']<0 for side in 'lr'):fails.append('elbow')
            if max(r['wrist_bend_deg'].values())>35:fails.append('wrist')
            r['failures']=fails
            if fails:print('## R68 FAIL',i+1,name,fails,r['arm_target_error_m'],r['shield_contacts'],r['wrist_bend_deg'],flush=True)
        print('## R68 phase complete',i+1,flush=True)
        (edit.OUT/'direction_checks.json').write_text(json.dumps(checks,indent=2))
    print('## R68 failures',sum(bool(r['failures']) for r in checks),'/',len(checks),flush=True)
if __name__=='__main__':main()
