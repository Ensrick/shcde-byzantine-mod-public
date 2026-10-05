"""Bounded equipment-only search; retain the approved native human pose."""
import sys,json,itertools
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import teardrop_option_r90 as kite
bank=kite.bank;motion=kite.motion

def main():
    s=motion.setup();idle=motion.r28.synchronize_seat(s['stage'],s['idle'][16])
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    cat=json.loads(kite.CATALOG.read_text());chi=next(e for e in cat['entries'] if e['key']=='almond_kite/chi_rho_gold')
    root,board,paint,_=kite.append_option(s,chi)
    rows=json.loads((bank.c.OUT/'fit_probe.json').read_text());frames=[]
    for j in range(32):
        frame,_=bank.rear.source.old.apply(s,j,rows)
        frames.append(bank.rear.approved.cache_source(s,bank.rear.source.correct(s,frame)))
    s['rear_curve']=bank.rear.approved.PoseCurve(frames)
    candidates=[dict(height=h,pitch=p,outward=o) for h,p,o in itertools.product((.70,.67),(0,6,12),(.02,.03,.04,.05))]
    results=[dict(parameters=params,maximum={k:0 for k in ('bow','string','arrow','horse','torso')},failed_samples=0) for params in candidates]
    diagnostic=[]
    for name,degrees,edit,_ in bank.AIMS:
        for t in (0,25/30,55/30,62/30,90/30,4):
            up=edit.upper(s,t);f,_=edit.combine(s,up,idle);edit.apply(s,f)
            trees=motion.shield.prior.target_trees(s)
            for row in results:
                kite.fit_root(s,root,board,**row['parameters'])
                contacts=motion.shield.prior.contacts(s,trees)
                for key,value in contacts.items():row['maximum'][key]=max(row['maximum'][key],value)
                if any(contacts[k] for k in ('bow','string','arrow','horse')) or (name in ('rear','rear_left','left','front_left') and t not in (0,4) and contacts['torso']):
                    row['failed_samples']+=1
                if name=='rear' and t==55/30 and row['parameters']==dict(height=.70,pitch=6,outward=.03):
                    diagnostic.append(dict(aim=name,parameters=row['parameters'],torso_by_part={o.name:len(kite.base.bm.tree_of([o]).overlap(trees['torso'])) for o in s['shieldparts']}))
        print('## R90 bounded equipment fit checked',name,flush=True)
    passing=[r for r in results if r['failed_samples']==0]
    passing.sort(key=lambda r:(.70-r['parameters']['height'],r['parameters']['pitch'],r['parameters']['outward']))
    output=dict(chosen=passing[0]['parameters'] if passing else None,passing=len(passing),
        limits=dict(height_m=[.67,.70],pitch_deg=[0,12],outward_m=[.02,.05]),
        body_pose_changed=False,full_action_clearance=False,candidates=results,diagnostic=diagnostic)
    (kite.OUT/'fitting_parameters.json').write_text(json.dumps(output,indent=2))
    assert passing, 'No bounded rigid fit passed. Preserve diagnostic; do not change approved rider pose.'
    print('## R90 selected equipment-only fitting',output['chosen'],flush=True)

if __name__=='__main__':main()
