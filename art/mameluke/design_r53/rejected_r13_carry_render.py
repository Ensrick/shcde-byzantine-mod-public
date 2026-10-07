"""R53 full-scene crown correction, compared with R52, no source writes."""
from pathlib import Path
import bpy,numpy as np,json,sys,shutil,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parent/'design_r52';D=Path('D:/CodexArt/shcde-mameluke-design');OUT=D/'design_r53'
shutil.copyfile(D/'design_r52'/'unchanged_r13_positions.npz',OUT/'unchanged_r13_positions.npz')
source=(P/'render.py').read_text(encoding='utf-8').split("g['VIEWS']['rump']=",1)[0]
source=source.replace("OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r52')", "OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r53')")
source=source.replace("z=np.load(OUT/'attachment_inputs.npz')", "z=np.load(Path('D:/CodexArt/shcde-mameluke-design/design_r52')/'attachment_inputs.npz')")
source=source.replace("q0=r7p[0];body0=", "original_loop={n:g['loop'][n].copy() for n in g['loop'].files}; new_loop=dict(np.load(OUT/'native_physics_loop_r53.npz')); original_r7=r7p.copy(); r7p=new_loop[g['ARMOR'][1]]\nq0=r7p[0];body0=")
globals()['__file__']=str(H/'render.py');exec(compile(source,str(P/'render.py'),'exec'),globals())
# Before is the actual R52 continuous, fixed-thickness trim, not raw R51j.
before=np.load(D/'design_r52'/'tail_trim_candidate.npz')['positions'];old.data=trim.data.copy()
for mod in list(old.modifiers):old.modifiers.remove(mod)
so=old.modifiers.new('R52 fixed thickness','SOLIDIFY');so.thickness=.003;so.offset=1.;so.use_even_offset=False
original_r13={name:positions.copy() for name,(_,positions) in g['TAIL'].items()};new_r13={}
for name,positions in original_r13.items():
 ti,bw,_,_=rp.closest_on_triangles(positions[0],original_r7[0],r7t)
 dq=np.array([(bw[:,:,None]*(r7p[k]-original_r7[k])[r7t[ti]]).sum(1) for k in range(33)])
 new_r13[name]=np.concatenate([positions,positions[:1]])+dq
# Preserve native R13 geometry/materials, carry it with its garment anchors.
def pose(ph,after):
 g['loop']=new_loop if after else original_loop
 for name,(cp,_) in list(g['TAIL'].items()):
  if name in original_r13:g['TAIL'][name]=(cp,new_r13[name] if after else original_r13[name])
 g['TAIL'][nm]=(trim,candidate) if after else (old,before)
 g['state'](True);g['m']['pose'](ph*.8/32,'riding',upper_t=g['UPPER_T']);g['set_barding'](ph)
 if after:
  i=int(np.floor(ph))%32;u=ph-np.floor(ph)
  for name,(cp,positions) in list(g['TAIL'].items()):
   q=(1-u)*positions[i]+u*positions[i+1];cp.data.vertices.foreach_set('co',q.ravel());cp.data.update()
 old.hide_render=after;trim.hide_render=not after;bpy.context.view_layer.update()
g['VIEWS']['rump']=(Vector((0,.55,1.15)),(-.55,-.7,-.45),1.3)
g['VIEWS']['rear']=(Vector((0,.55,1.12)),(0,-1,-.18),1.55)
checks=[]
for ph in np.arange(0,32,.5):
 pose(float(ph),True);tree,legflag=g['body_tree']();row={'phase':float(ph),'objects':{}}
 for label,ob in [('hind_armor',r7),('tail_trim',trim)]:
  q,tt=g['surface'](ob);inside,_=g['body_hits'](tree,legflag,q);pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),tt,all_triangles=True));row['objects'][label]={'inside':inside,'surface_crossing_pairs':len(pairs),'leg_crossing_pairs':sum(legflag[a] for a,b in pairs)}
 checks.append(row)
 if ph%8==0:print('## R53 check phase',ph,row['objects'],flush=True)
(H/'contact_audit.json').write_text(json.dumps(checks,indent=2)+'\n')
np.savez_compressed(OUT/'tail_trim_candidate.npz',positions=candidate,before_positions=before,**new_r13)
print('## R53 final contacts',json.dumps({nm:{'crossings':max(c['objects'][nm]['surface_crossing_pairs'] for c in checks),'leg_crossings':max(c['objects'][nm]['leg_crossing_pairs'] for c in checks),'inside':max(sum(v['vertices'] for v in c['objects'][nm]['inside'].values()) for c in checks)} for nm in ('hind_armor','tail_trim')}),flush=True)
assert all(c['objects'][label]['surface_crossing_pairs']==0 and sum(v['vertices'] for v in c['objects'][label]['inside'].values())==0 for c in checks for label in ('hind_armor','tail_trim')), 'Crown contact failed'
for ph in (0,8,16,25):
 for after in (False,True):
  pose(ph,after)
  for view in ('rump','rear','side'):g['shoot'](OUT/'stills'/f'{"after" if after else "before"}_{view}_p{ph:02d}.png',view,640)
for ph in range(0,32,2):
 for after in (False,True):
  pose(ph,after)
  for view in ('rump','side'):g['shoot'](OUT/'frames'/f'{"after" if after else "before"}_{view}'/f'{ph:02d}.png',view,512)
 print('## R53 stride frame',ph,flush=True)
assert g['sha'](g['ms'].MAM)==g['ms'].MAM_SHA
(H/'media_receipt.json').write_text(json.dumps({'frames':g['report']['frames'],'author_review':'pending','source_preserved':True},indent=2)+'\n')
print('## R53 native crown preview complete',flush=True)
