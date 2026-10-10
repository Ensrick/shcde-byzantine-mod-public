"""Reproduce trial A's independent-horse failure and test bounded translations.

Actual saved half-frame shaft and original upper-strap frame are used, not the
coarser motion solver from the initial fitting search. No scenes are written.
"""
import sys,json,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,calibrate

def main():
 bank=json.loads((O/'failed_trial_a/fitting_manifest.json').read_bytes())
 row=next(r for r in bank['sources'] if r['id']=='moving_aim_4')
 source=R/row['candidate'];assert read.sha(source)==row['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));ref=np.load(O/'_work/strap_reference.npy')
 cal=json.loads((O/'calibration.json').read_bytes())
 hrow=next(r for r in cal['sources'] if r['id']=='moving_aim_0')
 cache=np.load(O/('_work/'+hrow['cache']));tri=cache['Kenchoo_Body_CC0_Gaits_PROOF_triangles']
 horses=[]
 for i,phase in enumerate(hrow['poses']):
  p=cache['Kenchoo_Body_CC0_Gaits_PROOF_points_'+str(i)]
  horses.append((phase['frame'],p.min(0),p.max(0),BVHTree.FromPolygons(p,tri,all_triangles=True)))
 shaft=bpy.data.objects['R146_Shoulder_Lance'];strap=read.obj('BR_Spear_Strap');states=[]
 for i in range(241):
  f=691+i/2;read.frame(f);p,t=geo.world(shaft);s,_=geo.world(strap)
  rot,_,_=calibrate.torso_frame(ref,s);_,_,basis=np.linalg.svd(p-p.mean(0),full_matrices=False)
  axis=basis[0];axis*=1 if axis[2]>0 else -1
  states.append((f,p,t,rot,axis))
 results=[]
 for lift,out in ((0.,0.),(0.,.12),(0.,.16),(0.,.20),(.05,.12),(.05,.16),(.05,.20)):
  errors=[]
  for f,p,t,rot,axis in states:
   adjusted=p+lift*axis+rot@np.array([-out,0.,0.])
   lo=adjusted.min(0);hi=adjusted.max(0);tree=BVHTree.FromPolygons(adjusted,t,all_triangles=True)
   for phase,hlo,hhi,htree in horses:
    if np.any(hi<hlo) or np.any(lo>hhi):continue
    n=len(tree.overlap(htree))
    if n:errors.append({'frame':f,'horse_phase':phase,'pairs':n})
  results.append({'lift_m':lift,'outward_m':out,'half_frames':len(states),'horse_pairings':len(states)*len(horses),'failures':errors})
  print('## R146 REVISION',lift,out,'failures',len(errors),flush=True)
 (O/'revision_search.json').write_text(json.dumps({'baseline_sha256':row['candidate_sha256'],'results':results},indent=2)+'\n',encoding='utf-8')
 assert results[0]['failures'],'Failed baseline must reproduce'
 clear=[r for r in results[1:] if not r['failures']];assert clear
 chosen=min(clear,key=lambda r:r['lift_m']+r['outward_m'])
 option=row['option'].copy();option['below_support']-=chosen['lift_m'];option['outward']+=chosen['outward_m']
 (O/'revision_search.json').write_text(json.dumps({'baseline_sha256':row['candidate_sha256'],'results':results,'chosen':chosen,'candidate_option':option},indent=2)+'\n',encoding='utf-8')
 (O/'revision_chosen_fitting.json').write_text(json.dumps(option,indent=2)+'\n',encoding='utf-8')
 assert read.sha(source)==row['candidate_sha256']
if __name__=='__main__':main()
