"""Bounded no-edit equipped clearance search on cached complete source clips."""
import sys,json,itertools,time,os
from pathlib import Path
import numpy as np,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O))
import carry_motion as motion
sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read

def main():
 bank=json.loads((O/'calibration.json').read_bytes())
 original=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes())
 lib=R/original['canonical_library'];assert read.sha(lib)==original['canonical_library_sha256']
 with bpy.data.libraries.load(str(lib),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
 ob=b.objects[0];p=np.array([tuple(v.co) for v in ob.data.vertices]);ob.data.calc_loop_triangles();tris=[tuple(t.vertices) for t in ob.data.loop_triangles]
 _,_,s=np.linalg.svd(p-p.mean(0),full_matrices=False);a=s[0];a*=1 if a[2]>0 else -1
 z=p@a;base=p[np.abs(z-z.min())<.015].mean(0);rot=np.array(Vector(a).rotation_difference(Vector((0,0,1))).to_matrix());local=(p-base)@rot.T
 np.savez_compressed(O/'_work/canonical_lance.npz',points=local,triangles=np.array(tris))
 sources=[]
 for row in bank['sources']:
  data=np.load(O/('_work/'+row['cache']));parts=[]
  for i,pose in enumerate(row['poses']):
   parts.append({name:(data[name+'_points_'+str(i)].min(0),data[name+'_points_'+str(i)].max(0),BVHTree.FromPolygons(data[name+'_points_'+str(i)],data[name+'_triangles'],all_triangles=True)) for name in row['parts']})
  sources.append((row,parts))
 first=sorted(sources,key=lambda p:0 if p[0]['id'] in ('standing_aim_4','moving_aim_4','standing_aim_0','moving_aim_0') else 1)
 options=[];began=time.time()
 mode=os.environ.get('R146_PROBE_SET','upright');diagonal=mode=='diagonal';bounded=mode=='bounded';rearlean=mode=='rearlean';measured=mode=='measured'
 if measured:
  chest=json.loads((O/'body_frame.json').read_bytes())
  for row,_ in sources:row['poses']=next(r['poses'] for r in chest['sources'] if r['id']==row['id'])
 sets=((.95,.75),(.08,.16),(.14,.22),(.70,),(-.50,-.30,-.12)) if bounded else (((1.15,.95,.75),(.12,.20,.28),(.06,.14,.22),(.45,.70,1.0),(-.30,.12)) if diagonal else ((1.15,.95,.75,.55),(.05,.12,.20),(.06,.14,.22),(.08,.22),(-.08,)))
 if rearlean:sets=((.95,.75),(0.,.05,.10),(0.,.05),(-.45,-.70),(.35,.65))
 if measured:sets=((.80,.65),(.06,.12,.18),(0.,.06),(1.2,2.0),(1.2,2.0))
 for below,out,back,lx,ly in itertools.product(*sets):
  option={'below_support':below,'outward':out,'rearward':back,'up':.03,'lean_x':lx,'lean_y':ly}
  if bounded:option['carry_yaw_limit_deg']=25.
  if measured:option['actual_chest']=True;option['upright_weight']=.10
  bad=[];minimum=100.;matched=0
  for row,phases in first:
   supports,axes,bottoms=motion.motion(row['poses'],option)
   for i,parts in enumerate(phases):
    pts=motion.lance_points(local,axes[i],bottoms[i]);st=BVHTree.FromPolygons(pts,tris,all_triangles=True)
    for name,(lo,hi,tree) in parts.items():
     if np.any(pts.max(0)<lo) or np.any(pts.min(0)>hi):continue
     n=len(st.overlap(tree))
     if n:bad.append({'action':row['id'],'frame':row['poses'][i]['frame'],'part':name,'surface_pairs':n});break
    matched+=1
    if bad:break
   if bad:break
  options.append({'option':option,'checked_poses':matched,'first_failure':bad[:1],'clear':not bad})
  if not bad:
   print('## R146 CLEAR OPTION',json.dumps(option),matched,'complete phases',flush=True)
  if len(options)%12==0:print('## R146 PROBE',len(options),round(time.time()-began,1),'s',flush=True)
 prefix='measured_' if measured else ('rearlean_' if rearlean else ('bounded_' if bounded else ('diagonal_' if diagonal else '')))
 (O/(prefix+'fitting_search.json')).write_text(json.dumps({'schema':'r146-sampled-shoulder-carry-search/1','options':options,'poses_per_action':len(bank['phases']),'source_count':len(sources),'original_sources_untouched':True},indent=2)+'\n',encoding='utf-8')
 valid=[r['option'] for r in options if r['clear']]
 assert valid,'No complete shoulder carry option clears sampled equipped actions'
 # Keep as much below the shoulder as possible, then prefer a close fitting.
 chosen=min(valid,key=lambda r:(-r['below_support'],r['outward']+r['rearward'],r['lean_x']))
 (O/(prefix+'chosen_fitting.json')).write_text(json.dumps(chosen,indent=2)+'\n',encoding='utf-8')
 print('## R146 CHOSEN',json.dumps(chosen),flush=True)
if __name__=='__main__':main()
