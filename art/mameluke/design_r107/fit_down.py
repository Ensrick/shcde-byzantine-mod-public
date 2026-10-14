from pathlib import Path
import json,sys,math,importlib.util,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm,fit_clearance as fc
x=arm.open_source();scope=fc.c.install_cuff_scope();rows=[];valid=[]
for px in [-10,-5,0]:
 for pz in [-18,-22,-26]:
  for flex in [10,15,20]:
   values=[px,pz,flex,15];data=arm.set_arm(x,values);saber=fc.c.saber_contacts(x);hand=fc.hand_gear();cuff=fc.c.cuff_contacts(scope)
   blade=np.array(data['tip'])-np.array(data['hand']);pitch=math.degrees(math.asin(blade[2]/np.linalg.norm(blade)));upper=np.array(data['elbow'])-np.array(data['shoulder']);angle=math.degrees(math.acos(-upper[2]/np.linalg.norm(upper)))
   clear=not hand and all(z['intentional_original_hand_grip'] for z in saber) and cuff[fc.c.f.CUFF]['crossings']==0
   row={'controls':values,**data,'hand_gear':hand,'saber':saber,'cuff':cuff,'blade_pitch_deg':pitch,'upperarm_angle_from_down_deg':angle,'clear':clear};rows.append(row)
   if clear and pitch<-22 and angle<36:valid.append(row)
   print('## down-rest constrained',values,'clear',clear,'pitch',pitch,'handGear',hand,flush=True)
fc.c.remove_cuff_scope(scope);(H/'down_fit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');assert valid,'No complete feasible down-rest pose; preserve evidence'
chosen=min(valid,key=lambda r:r['blade_pitch_deg']);out=H/'arm_fit_down.json';assert not out.exists();out.write_text(json.dumps(chosen,indent=2),encoding='utf-8');print('## chosen forward-wrist down rest',json.dumps(chosen),flush=True)
