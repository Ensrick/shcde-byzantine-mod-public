"""Inspect current equipped right-arm/quiver conflict before changing carry."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r40_motion',HERE/'motion.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup();sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);data=json.loads((HERE/'fitted_probe.json').read_text())['basis'];root=a.m.prior.prior.source;root.OUT=a.OUT
rows=[]
for kind,index,j in [('walk',2,24),('walk',3,40),('run',2,24)]:
 p=a.c.br.Pose(sen.rig).fk({n:Matrix(m) for n,m in data[kind][index].items()})
 f=a.frame(sen,p,kind,j)
 print('## arm heads',kind,j,{n:list(p.head(n)) for n in ('upperarm_r','lowerarm_r','hand_r')},'front',list(sen.chest_front(p)),flush=True)
 for label,angle in [('left',90),('right',-90),('rear',180)]:root.render(sen,f,'conflict_'+kind+'_'+str(j)+'_'+label,angle)
 for forward in (40,50,60):
  trial=p.clone();trial.rotate('upperarm_r',Quaternion(sen.chest_rot(trial)@Vector((1,0,0)),math.radians(-forward)))
  sen.tt.rotation_euler.z=0;a.m.old.show(sen,a.frame(sen,trial,kind,j));hits,contacts=a.a.totals(sen,sel,allowed);q=a.a.quiver_contacts(sen,sel,'r')
  row={'kind':kind,'j':j,'forward_deg':forward,'body_hits':hits,'quiver_pairs':q,'head':list(trial.head('hand_r'))};rows.append(row);print('## carry probe',row,flush=True)
  if not hits and not q:
   root.render(sen,a.frame(sen,trial,kind,j),'clear_'+kind+'_'+str(j)+'_right',-90);break
a.write('carry_trials.json',rows)
