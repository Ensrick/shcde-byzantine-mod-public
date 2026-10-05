"""Diagnostic: test mirrored controller ranges; no Blender scene mutation."""
from pathlib import Path
import json,numpy as np,re
HERE=Path(__file__).resolve().parent/'aligned';SIDE='r'
base=(HERE.parent.parent/'arm_foundation_r7/fit.py').read_text().split('\nbest=None;rng=')[0]
base=base.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())","data=json.loads((HERE/'channel_calibration.json').read_text())['arms'][SIDE]")
base=re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',base)
base=base.replace('out=E[0]-S[0]','out=S[0]-E[0]').replace('np.array([.08,-.10,-.19])','np.array([-.08,-.10,-.19])')
base=base.replace('[-25,-25,-25,','[-60,-60,-60,').replace('[40,25,15,','[60,60,60,').replace(',-35,-12,-10',',-90,-12,-10').replace(',35,12,10',',90,12,10')
base=base.replace("3*max(0,m['normal'][2]+.40)","0*m['normal'][2]")
result={}
for sign in [1,-1]:
 code=base.replace("shaft=unit(np.array(data['target_shaft_rig_preheight']))",f"shaft={sign}*unit(np.array(data['target_shaft_rig_preheight']))")
 ns={'__file__':str(Path(__file__)),'HERE':HERE,'SIDE':SIDE};exec(compile(code,str(__file__),'exec'),ns)
 best=None;rng=np.random.default_rng(7192)
 for attempt in range(12):
  x,cost=ns['fit'](rng.uniform(ns['lo']*.6,ns['hi']*.6),250)
  if best is None or cost<best[1]:best=x,cost
 x,cost=best;m=ns['measurements'](x);angles=np.degrees(x)
 controls={'shoulder':angles[:3].tolist(),'flex':float(angles[3]+ns['setup']['neutral_flex_deg']),
 'forearm':float(angles[4]),'wrist':[float(angles[5]),0,float(angles[6])]}
 d={'controls':controls,'position_error_m':float(np.linalg.norm(m['palm']-ns['target'])),
 'shaft_width_angle_deg':float(np.degrees(np.arccos(np.clip(m['width']@ns['shaft'],-1,1)))),
 'normal':m['normal'].tolist(),'cost':cost,'S':m['S'].tolist(),'E':m['E'].tolist(),
 'expected_matrices':{n:M.tolist() for n,M in m['M'].items()}}
 result[str(sign)]=d;print('## Right reach diagnostic',sign,json.dumps({k:v for k,v in d.items() if k!='expected_matrices'}),flush=True)
(HERE/'right_reach_probe.json').write_text(json.dumps(result,indent=2))
