"""Native full-scene R53 rejection / R54 close-fit comparison."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design');OUT=D/'design_r54'
s=(H.parent/'design_r53/render.py').read_text(encoding='utf-8').split('checks=[]',1)[0]
s=s.replace('design_r53','design_r54').replace('native_physics_loop_r53.npz','native_physics_loop_r54.npz')
exec(compile(s,str(H/'render.py'),'exec'),globals())
original_loop=dict(np.load(D/'design_r53/native_physics_loop_r53.npz'))
before=np.load(D/'design_r53/tail_trim_candidate.npz')['positions']
new_r13=dict(np.load(OUT/'fitted_r13_positions.npz'))
horse_mesh=g['horse_mesh'];saved=np.load(OUT/'horse_bind_original.npz');probe=np.load(OUT/'horse_weight_probe.npz');weights=saved['weights'];group_names=saved['names'];moved=probe['moved'];changed=np.where(moved>0)[0].tolist();transfer=[n for n in group_names if n.startswith(('BackShoulder.','BackLeg.','BackUpperLeg.'))];fade=probe['fade']
assert [x.name for x in horse_mesh.vertex_groups]==group_names.tolist(), 'Horse group order changed since weight capture'
def install_weights(after):
 for i in changed:
  for n in transfer:
   gi=horse_mesh.vertex_groups[str(n)];w=weights[i,gi.index];gi.add([i],float(w*(1-fade[i]) if after else w),'REPLACE')
  back=horse_mesh.vertex_groups['Back'];back.add([i],float(weights[i,back.index]+(moved[i] if after else 0)),'REPLACE')
oldpose=pose
def pose(ph,after):
 install_weights(after);oldpose(ph,after)
checks=[]
labels=[('hind_armor',r7),('tail_trim',trim),('unchanged_front',g['garments'][g['ARMOR'][0]])]+[(n,g['TAIL'][n][0]) for n in original_r13]
for ph in np.arange(0,32,.5):
 pose(float(ph),True);tree,legflag=g['body_tree']();row={'phase':float(ph),'objects':{}}
 for label,ob in labels:
  q,tt=g['surface'](ob);inside,_=g['body_hits'](tree,legflag,q);pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),tt,all_triangles=True));row['objects'][label]={'inside':inside,'surface_crossing_pairs':len(pairs),'leg_crossing_pairs':sum(legflag[a] for a,b in pairs)}
 checks.append(row)
 if ph%8==0:print('## R54 actual assembly check',ph,row['objects'],flush=True)
(H/'contact_audit.json').write_text(json.dumps(checks,indent=2)+'\n')
passed=all(o['surface_crossing_pairs']==0 and sum(v['vertices'] for v in o['inside'].values())==0 for row in checks for o in row['objects'].values())
print('## R54 contact gate',passed,flush=True)
# Retain diagnostic stills even if gate refuses complete review media.
for ph in (0,8,16,25):
 for after in (False,True):
  pose(ph,after)
  for view in ('rump','rear','side'):g['shoot'](OUT/'stills'/f'{"after" if after else "before"}_{view}_p{ph:02d}.png',view,640)
assert passed,'R54 candidate requires further fit correction; diagnostic stills only'
np.savez_compressed(OUT/'tail_trim_candidate.npz',positions=candidate,**new_r13)
for ph in range(0,32,2):
 pose(ph,True)
 for view in ('rump','side','game'):g['shoot'](OUT/'frames'/f'after_{view}'/f'{ph:02d}.png',view,512)
 print('## R54 complete stride phase',ph,flush=True)
assert g['sha'](g['ms'].MAM)==g['ms'].MAM_SHA
(H/'media_receipt.json').write_text(json.dumps({'frames':g['report']['frames'],'author_review':'pending','source_preserved':True,'comparison_before':'R53 rejected static crown'},indent=2)+'\n')
print('## R54 native close-fit candidate complete',flush=True)
