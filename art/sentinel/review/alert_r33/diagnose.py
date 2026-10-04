import importlib.util,math,json
from pathlib import Path
from mathutils import Matrix,Vector
p=Path(__file__).with_name('alert.py');sp=importlib.util.spec_from_file_location('diag_alert',p);a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup();f=a.sample(sen,0);pose=f['pose'];mount=pose.m['hand_l'].inverted()@f['bow']
print('DIAG H',sen.H,flush=True)
print('DIAG bones',{n:list(pose.head(n)) for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')},flush=True)
print('DIAG bow',f['bow'],flush=True)
rows=[]
for height in (.88,1.,1.1):
 for roll in range(-180,181,30):
  bow=a.c.bs.frame_z((.38,-.16,height),(0,0,1),roll,(1,0,0));hand=bow@mount.inverted()
  for swivel in range(-180,181,30):
   trial,rep=a.m.old.fit.fixed(sen,pose,'l',hand,swivel)
   wrist=a.c.br.wrist_bend(trial,'l',sen.grip['l']['straight']);drop=(sen.H@trial.head('upperarm_l')).z-(sen.H@trial.head('lowerarm_l')).z
   rows.append({'height':height,'roll':roll,'swivel':swivel,'wrist':wrist,'drop':drop,'lateral':abs((trial.head('lowerarm_l')-trial.head('upperarm_l')).x),'rep':rep})
print('DIAG lowered', sorted([r for r in rows if r['drop']>.19 and r['rep']['short_mm']<.05],key=lambda r:r['wrist'])[:10],flush=True)
print('DIAG wrists',sorted(rows,key=lambda r:r['wrist'])[:10],flush=True)
