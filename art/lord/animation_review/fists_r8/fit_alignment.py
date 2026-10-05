"""Fit intact native fist sockets with full shoulder/elbow/forearm/wrist FK."""
from pathlib import Path
import json,re,numpy as np
HERE=Path(__file__).resolve().parent/'aligned'
base=(HERE.parent.parent/'arm_foundation_r7/fit.py').read_text()
base=base.split('\nbest=None;rng=')[0]
base=base.replace('HERE=Path(__file__).resolve().parent;data=json.loads((HERE/\'calibration.json\').read_text())',"data=json.loads((HERE/'channel_calibration.json').read_text())['arms'][SIDE]")
base=base.replace(',-35,-12,-10',',-90,-12,-10').replace(',35,12,10',',90,12,10')
result={}
for side in 'lr':
 code=base
 if side=='r':
  code=re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',code)
  code=code.replace('out=E[0]-S[0]','out=S[0]-E[0]').replace('np.array([.08,-.10,-.19])','np.array([-.08,-.10,-.19])')
  code=code.replace('[-25,-25,-25,','[-25,-50,-25,').replace('[40,25,15,','[60,50,25,')
 # Both native cavity axes point toward the butt: left palm overhand, right
 # palm supporting underneath. Source-native fist shapes remain unchanged.
 code=code.replace("shaft=unit(np.array(data['target_shaft_rig_preheight']))","shaft=unit(np.array(data['target_shaft_rig_preheight']))")
 if side=='l':code=code.replace('N=unit(np.cross(D,width))','N=-unit(np.cross(D,width))')
 # Direction is measured from the source cavity and visually reviewed. A
 # guessed palm sign is not an anatomical constraint on the intact fist.
 code=code.replace("3*max(0,m['normal'][2]+.40)","0*m['normal'][2]")
 code=code.replace("down=S[2]-E[2];out=E[0]-S[0];forward=S[1]-E[1]", "down=(S-E)@np.array(data['body_frame']['up']);out=(E-S)@np.array(data['body_frame']['out']);forward=(E-S)@np.array(data['body_frame']['forward'])")
 code=code.replace("down=S[2]-E[2];out=S[0]-E[0];forward=S[1]-E[1]", "down=(S-E)@np.array(data['body_frame']['up']);out=(E-S)@np.array(data['body_frame']['out']);forward=(E-S)@np.array(data['body_frame']['forward'])")
 code=code.replace('forward-.155','forward-.158')
 code=code.replace('150*np.array(penalties)','2000*np.array(penalties)')
 ns={'__file__':str(Path(__file__)),'HERE':HERE,'SIDE':side};exec(compile(code,str(__file__),'exec'),ns)
 best=None;rng=np.random.default_rng(8621)
 for attempt in range(12):
  start=rng.uniform(ns['lo']*.6,ns['hi']*.6)
  x,cost=ns['fit'](start,300)
  if best is None or cost<best[1]:best=x,cost
 x,cost=best;m=ns['measurements'](x);angles=np.degrees(x);setup=ns['setup']
 controls={'shoulder':angles[:3].tolist(),'flex':float(angles[3]+setup['neutral_flex_deg']),
 'forearm':float(angles[4]),'wrist':[float(angles[5]),0,float(angles[6])]}
 result[side]={'controls':controls,'position_error_m':float(np.linalg.norm(m['palm']-ns['target'])),
 'shaft_width_angle_deg':float(np.degrees(np.arccos(np.clip(m['width']@ns['shaft'],-1,1)))),
 'native_palm_normal_rig':m['normal'].tolist(),'cost':cost,'expected_matrices':{n:M.tolist() for n,M in m['M'].items()}}
 print('## Native fist fit',side,json.dumps({k:v for k,v in result[side].items() if k!='expected_matrices'}),flush=True)
(HERE/'fit_channel_probe.json').write_text(json.dumps({'status':'diagnostic; needs independent skin/contact/visual review','arms':result},indent=2))
assert all(r['position_error_m']<.002 and r['shaft_width_angle_deg']<5 for r in result.values()),'Native cavity target not reached'
(HERE/'fit.json').write_text(json.dumps(result,indent=2))
