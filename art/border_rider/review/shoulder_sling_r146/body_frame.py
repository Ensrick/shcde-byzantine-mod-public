"""Calibrate the captured torso from its exact rigid chest-clasp display.

The old stow strap is not an anatomical frame. Original bones are static in
these frozen display files, so corresponding captured body vertices are used.
"""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read,geometry_reader as geo
def fit(a,b):
 ac=a.mean(0);bc=b.mean(0);u,s,vt=np.linalg.svd((a-ac).T@(b-bc));rot=vt.T@u.T
 if np.linalg.det(rot)<0:vt[-1]*=-1;rot=vt.T@u.T
 off=bc-rot@ac
 return rot,off,float(np.linalg.norm(a@rot.T+off-b,axis=1).max())
def captured_anchor(reference,current,point):
 # Frozen display keys interpolate world-space coordinates. An affine fit
 # measures that actual half-frame host (tiny interpolation flattening included)
 # without altering it or moving the fitting. Whole-frame motion uses fit().
 transform,_,_,_=np.linalg.lstsq(np.column_stack((reference,np.ones(len(reference)))),current,rcond=None)
 return np.append(point,1.)@transform
def main():
 cal=json.loads((O/'calibration.json').read_bytes());refrow=next(r for r in cal['sources'] if r['id']=='standing_aim_0');source=R/refrow['source'];assert read.sha(source)==refrow['source_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));display=bpy.data.objects['BR_R89_Chest_Clasp'];read.frame(691);ref,_=geo.world(display);indices=list(range(len(ref)))
 assert len(indices)>20,('No stable clasp selection',len(indices))
 np.savez_compressed(O/'_work/body_reference.npz',points=ref,indices=indices)
 records=[]
 for row in cal['sources']:
  src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));display=bpy.data.objects['BR_R89_Chest_Clasp'];poses=[]
  for i,p in enumerate(row['poses']):
   read.frame(p['frame']);actual,_=geo.world(display);rot,off,error=fit(ref,actual)
   poses.append({'frame':p['frame'],'rotation':rot.tolist(),'translation':off.tolist(),'fit_error':error})
  records.append({'id':row['id'],'poses':poses,'max_residual_m':max(p['fit_error'] for p in poses)})
  assert records[-1]['max_residual_m']<.00001,'Clasp is not a rigid torso frame'
  print('## R146 actual chest frame',row['id'],'vertices',len(indices),'residual',records[-1]['max_residual_m'],flush=True)
 (O/'body_frame.json').write_text(json.dumps({'schema':'r146-captured-chest-frame/1','reference_source':refrow,'object':'BR_R89_Chest_Clasp','indices':indices,'source_vertex_count':len(ref),'sources':records,'bone_pose_not_authority':True,'horse_forward':[0,-1,0],'reference_rider_forward':[0,-1,0],'reference_rider_back':[0,1,0]},indent=2)+'\n',encoding='utf-8')
 assert read.sha(source)==refrow['source_sha256']
if __name__=='__main__':main()
