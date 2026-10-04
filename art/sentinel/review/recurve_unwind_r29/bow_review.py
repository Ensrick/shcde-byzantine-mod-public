"""Fixed-camera old/new bow and full half-frame local geometry continuity."""
import importlib.util,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r29_common_compare',HERE/'common.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
def main():
 sen=m.setup(False);new=sen.flex;sen.flex=m.bm.base.Bow(sen);f=m.sample(sen,2.65)
 for view,angle in [('close',45),('profile',90)]:m.render(sen,f,'before_'+view,angle)
 sen.flex=new
 for view,angle in [('close',45),('profile',90)]:m.render(sen,f,'after_'+view,angle)
 rows=[];previous=None;peakstep=0.;maxgrip=0.;closed=[];fixed=np.abs(new.original[:,2])<=.10
 for j in range(471):
  f=m.sample(sen,j/120);betas,pts,k,report=new.solve(f['bow'].inverted()@f['nock']);co=new.original.copy()
  for side,p in new.parts.items():
   ids=np.flatnonzero(new.original[:,2]*p['sign']>.10);co[ids]=new.deform(new.original[ids],side,betas[side])
  maxgrip=max(maxgrip,float(np.abs(co[fixed]-new.original[fixed]).max()))
  if previous is not None:peakstep=max(peakstep,float(np.linalg.norm(co-previous,axis=1).max()))
  previous=co
  if j in (0,470):closed.append(float(np.abs(co-new.original).max()))
  rows.append({'time_s':j/120,'mechanics':report})
 report={'source_sha256':m.c.shot.sha(m.SOURCE),'bow_recipe_sha256':m.c.shot.sha(HERE/'bow.py'),'sample_count':471,'selected_geometry':new.selection,'fixed_grip_max_error_m':maxgrip,'first_last_braced_mesh_error_m':closed,'max_halfstep_local_mesh_displacement_m':peakstep,'loaded_reverse_turn_max_rad':max(q['negative_turn_radians'] for r in rows for q in r['mechanics'].values() if q['opening_fraction']>.99),'string_length_max_error_m':max(abs(q['string_length_error_m']) for r in rows for q in r['mechanics'].values()),'centreline_segment_length_max_error_m':max(q['centreline_length_error_m'] for r in rows for q in r['mechanics'].values()),'samples':rows,'limitations':'Fixed centreline segment lengths and geometric string constraints, not material stiffness/strain/force validation. Local vertex displacement is sampled continuity, not swept collision.'}
 assert maxgrip==0 and max(closed)<1e-7 and report['loaded_reverse_turn_max_rad']==0
 m.write('bow_geometry_audit.json',report)
 print('## R29 BOW GEOMETRY',json.dumps({k:v for k,v in report.items() if k!='samples'}),flush=True)
if __name__=='__main__':main()
