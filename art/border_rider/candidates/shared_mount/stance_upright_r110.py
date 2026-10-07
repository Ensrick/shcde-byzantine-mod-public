"""R110 adapter: the R34 upright attentive (selected) stance for the cape capture.

Static pose, built exactly as render_upright_selected_r34.py builds it: R28
relaxed frame 0 -> R33 raised bow forearm -> R34 upright spine/neck/head. It is
held for the whole 4 s over the standing horse (stationary_shot lower body).
The braced string's nock keeps the shot rest key's bow-space position; no arrow
is nocked. Shield, flex and checks are the approved riding-shot stack.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
import selected_stance_r33 as ready
import upright_selected_r34 as upright
setup=prior.setup;lower=prior.lower;combine=prior.combine;apply=prior.apply

def check(s,up,low,f,carry,bow,fitting):
    # The approved R28/R34 rest already has the right elbow slightly in the
    # torso (probe_stance_r110.py: 17 pairs, the same over idle frames 0 and
    # 16). The shot stack's stricter elbow guard flags it. Accept exactly that
    # pre-existing right-elbow contact, measured on the unedited relaxed R28
    # frame; any left-elbow contact or a larger right one still fails.
    result=prior.check(s,up,low,f,carry,bow,fitting)
    left,right=result['elbow_contacts']['l'],result['elbow_contacts']['r'];base=s['r110_baseline']
    left_clear=not left['elbow_torso_pairs'] and left['elbow_capsule_clearance_m']>=0
    right_as_approved=right['elbow_torso_pairs']<=base['pairs'] and right['elbow_capsule_clearance_m']>=base['clearance']-1e-6
    if 'elbow_body' in result['failures'] and left_clear and right_as_approved:
        result['failures'].remove('elbow_body');result['accepted_preexisting_right_elbow']=base
    return result

def upper(s,t):
    if 'r110_stance' not in s:
        stage=s['stage'];rest=prior.upper(s,0)
        relaxed=prior.r28.synchronize_seat(stage,s['idle'][0])
        before,_=ready.frame(stage,relaxed);stance,_=upright.frame(stage,before)
        nock_bow=rest['bow_m'].inverted()@rest['nock']
        # Baseline: apply the unedited relaxed R28 frame as both halves and
        # measure it, before any capture sample is applied.
        relaxed_up={**rest,'pose':relaxed['pose'],'bow_m':relaxed['bow_m'],'spear':relaxed['spear'],
            'nock':relaxed['bow_m']@nock_bow,'arrow':None,'time_s':0}
        f,carry=prior.combine(s,relaxed_up,relaxed);bow,fitting=prior.apply(s,f)
        r=prior.check(s,relaxed_up,relaxed,f,carry,bow,fitting)['elbow_contacts']['r']
        s['r110_baseline']=dict(pairs=r['elbow_torso_pairs'],clearance=r['elbow_capsule_clearance_m'])
        print('## R110 relaxed right-elbow baseline',s['r110_baseline'],flush=True)
        s['r110_stance']={**rest,'pose':stance['pose'],'bow_m':stance['bow_m'],'spear':stance['spear'],
            'nock':stance['bow_m']@nock_bow,'arrow':None}
    f=dict(s['r110_stance']);f['time_s']=t
    return f
