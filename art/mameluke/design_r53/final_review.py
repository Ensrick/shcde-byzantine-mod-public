"""Final game-camera preview and R13 carry contacts; no main media overwrite."""
from pathlib import Path
import json,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
src=H/'render.py';prefix=src.read_text(encoding='utf-8').split('checks=[]',1)[0];exec(compile(prefix,str(src),'exec'),globals())
checks=[]
for ph in np.arange(0,32,.5):
 row={'phase':float(ph),'states':{}}
 for after in (False,True):
  pose(float(ph),after);tree,legflag=g['body_tree']();items={}
  for name in original_r13:
   ob=g['TAIL'][name][0];q,tt=g['surface'](ob);hit,_=g['body_hits'](tree,legflag,q);pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),tt,all_triangles=True));items[name]={'inside':hit,'crossing_pairs':len(pairs),'leg_crossing_pairs':sum(legflag[a] for a,b in pairs)}
  row['states']['after' if after else 'before']=items
 checks.append(row)
 if ph%8==0:print('## R53 accessory phase',ph,flush=True)
(H/'accessory_contacts.json').write_text(json.dumps(checks,indent=2)+'\n')
summary={}
for state in ('before','after'):
 summary[state]={name:{'inside_max':max(sum(x['vertices'] for x in c['states'][state][name]['inside'].values()) for c in checks),'leg_crossings_max':max(c['states'][state][name]['leg_crossing_pairs'] for c in checks),'crossings_max':max(c['states'][state][name]['crossing_pairs'] for c in checks)} for name in original_r13}
print('## R53 accessory comparison',json.dumps(summary),flush=True)
assert all(x['crossing_pairs']==0 and sum(v['vertices'] for v in x['inside'].values())==0 for c in checks for x in c['states']['after'].values()), 'Tail accessory clearance failed'
for ph in range(0,32,2):
 pose(ph,True);g['shoot'](OUT/'frames'/'after_game'/f'{ph:02d}.png','game',512)
print('## R53 game camera ready',flush=True)
