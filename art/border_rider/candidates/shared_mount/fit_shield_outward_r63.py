"""Scoped proximal shield fitting after the outward arm correction."""
import sys,json
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_outward_r63 as correction
old=correction.old;fit=correction.fit;base=correction.base;r62=correction.r62;OUT=correction.OUT
def main():
    s=old.setup();mount=s['mount'].copy();rows=json.loads((OUT/'fit_probe.json').read_text());results=[]
    refined='--refine' in sys.argv
    for shift in ((.05,.055,.06,.065,.07) if refined else (0,.04,.08,.10,.12,.14)):
        s['mount']=Matrix.Translation((0,-shift,0))@mount
        samples=[]
        for i in ((13,14,17,23) if refined else (11,17,20,23)):
            original=old.apply(s,i);f=r62.restore(s,original,rows[i]);fit.apply_frame(s,f)
            samples.append(dict(phase=i+1,contacts=old.contacts(s)))
        row=dict(proximal_shift_m=shift,samples=samples);results.append(row)
        print('## R63 shield fitting',shift,samples,flush=True)
    trials=OUT/('shield_fit_final_trials.json' if refined else 'shield_fit_trials.json')
    trials.write_text(json.dumps(results,indent=2),encoding='utf-8')
    acceptable=[r for r in results if all(not any(v for k,v in s['contacts'].items()) for s in r['samples'])]
    if not acceptable:raise RuntimeError('No tested mount clears all contact targets')
    candidate=acceptable[0]
    target=OUT/('shield_fit_final.json' if refined else 'shield_fit.json')
    target.write_text(json.dumps(dict(proximal_shift_m=candidate['proximal_shift_m'],
        source_mount_sha256=base.sha(old.OUT/'mount.json'),trial_receipt_sha256=base.sha(trials),
        scope='Rigid board and unchanged native rear handle shift along the actual supported forearm toward elbow; no independent shield rotation or geometry changes.',
        limitations=['Four critical keyed poses only; full action sweep and visual support review pending.']),indent=2),encoding='utf-8')
if __name__=='__main__':main()
