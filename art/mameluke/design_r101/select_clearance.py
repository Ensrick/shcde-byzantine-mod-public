from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_real_wrist as f
c=f.c;trials=[];chosen=None
for clearance in [.003,.004,.005]:
 c.open_source();delta,original,final=f.apply(clearance);rows=[]
 for phase in [1,37,73,109,145]:c.a.frame(phase);rows.append(c.contact())
 trial={'clearance_m':clearance,'checks':rows};trials.append(trial);print('## Rim clearance',clearance,[r['crossing_pairs'] for r in rows],flush=True)
 if all(r['crossing_pairs']==0 for r in rows):chosen=clearance;break
(H/'clearance_trials.json').write_text(json.dumps({'trials':trials,'chosen_clearance_m':chosen,'fresh_R99_source_for_each_trial':True},indent=2),encoding='utf-8')
assert chosen,'Do not promote unresolved intersections'
