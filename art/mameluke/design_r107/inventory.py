from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm
x=arm.open_source();rows=[]
for px,pz,flex in [(0,0,25),(-15,0,30),(-25,0,40),(0,-15,30),(10,-10,35)]:
 for wrist in [-24,0,24]:
  v=[px,pz,flex,wrist];r=arm.set_arm(x,v);rows.append({'controls':v,**r});print('## arm anatomy',json.dumps(rows[-1]),flush=True)
(H/'calibration.json').write_text(json.dumps({'source':x['source'],'neutral':x['neutral'],'poses':rows},indent=2),encoding='utf-8')
