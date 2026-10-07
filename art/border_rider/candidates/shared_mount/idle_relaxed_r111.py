"""R111 adapter: the approved R28 relaxed mounted idle for the cape capture.

Plays the native Horse Archer idle table (base.bid.IDLE_TABLE, 71 entries x
150 ms, as R28/R58 did) at 30 fps over 320 samples (10.67 s; the last sample is
the table's first entry again, so the cycle closes). Between table entries the
whole rider and the idling horse are blended linearly, as R58 keyed its clock.
The rider pose is the approved R28 frame; nothing is re-posed. The braced
string keeps the shot rest key's bow-space nock; no arrow.

The shot stack's elbow guard flags contacts already present in the approved
R28 phases (probe_stance_r110.py). check() accepts elbow contact only up to the
worst measured on the unedited approved phases themselves; every other guard
stays strict.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
setup=prior.setup;combine=prior.combine;apply=prior.apply
ENTRY_S=.15
COUNT=320

def table():
    bid=getattr(prior.base,'bid',None)
    if bid is None:
        sys.path.insert(0,str(HERE.parents[1]));import build_idle_death as bid
    return bid.IDLE_TABLE

def _pair(s,t):
    rows=table();x=(t/ENTRY_S)%len(rows);k=int(x);u=x-k
    return s['idle'][rows[k]-1],s['idle'][rows[(k+1)%len(rows)]-1],u

def lower(s,t,offset=0):
    stage=s['stage'];a,b,u=_pair(s,t)
    horse_basis={n:prior.blend(a['horse_basis'][n],b['horse_basis'][n],u) for n in a['horse_basis']}
    hp=prior.r26.evaluate_horse(stage,horse_basis)
    ba,bb=a['pose'].basis(),b['pose'].basis()
    p=prior.base.br.Pose(stage.sc.rig).fk({n:prior.blend(ba[n],bb[n],u) for n in ba})
    bow=p.m['hand_l']@a['pose'].m['hand_l'].inverted()@a['bow_m']
    spear=p.m['spine_03']@a['pose'].m['spine_03'].inverted()@a['spear']
    f={**a,'pose':p,'horse_basis':horse_basis,'hp':hp,'frame':round(t,8),'action':'R111_R28_Idle','bow_m':bow,'spear':spear}
    return prior.r28.synchronize_seat(stage,f)

def _up(s,low,t):
    rest=s['r111_rest']
    return {**rest,'pose':low['pose'],'bow_m':low['bow_m'],'spear':low['spear'],
            'nock':low['bow_m']@s['r111_nock'],'arrow':None,'time_s':t}

def upper(s,t):
    if 'r111_rest' not in s:
        rest=prior.upper(s,0);s['r111_rest']=rest;s['r111_nock']=rest['bow_m'].inverted()@rest['nock']
        worst={'l':0,'r':0};clear={'l':1.,'r':1.}
        for phase in sorted(set(table())):
            low=prior.r28.synchronize_seat(s['stage'],s['idle'][phase-1]);up=_up(s,low,0)
            f,carry=combine(s,up,low);bow,fitting=apply(s,f)
            elbows=prior.check(s,up,low,f,carry,bow,fitting)['elbow_contacts']
            for side in 'lr':
                worst[side]=max(worst[side],elbows[side]['elbow_torso_pairs'])
                clear[side]=min(clear[side],elbows[side]['elbow_capsule_clearance_m'])
        s['r111_baseline']=dict(pairs=worst,clearance=clear)
        print('## R111 approved idle elbow baseline',s['r111_baseline'],flush=True)
    return _up(s,lower(s,t),t)

def check(s,up,low,f,carry,bow,fitting):
    result=prior.check(s,up,low,f,carry,bow,fitting);base=s['r111_baseline']
    within=all(result['elbow_contacts'][k]['elbow_torso_pairs']<=base['pairs'][k] and
               result['elbow_contacts'][k]['elbow_capsule_clearance_m']>=base['clearance'][k]-.001 for k in 'lr')
    if 'elbow_body' in result['failures'] and within:
        result['failures'].remove('elbow_body');result['accepted_preexisting_elbow']=base
    return result
