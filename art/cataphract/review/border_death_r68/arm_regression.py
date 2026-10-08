"""Same endpoint measurements on preserved rejected and current fits."""
import sys,runpy,json,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;sys.argv=['blender','--','regression']
ns=runpy.run_path(str(H/'death.py'));globals().update({k:v for k,v in ns.items() if not k.startswith('__')})
for o in scene.objects:
 for m in o.modifiers:m.show_viewport=m.show_render=False
results={}
for file in ['native_arm_keys_trial1.json','native_arm_keys_trial2.json','native_arm_keys.json']:
 keys=json.loads((H/file).read_text());rows=[]
 for f in np.arange(1,73.5,.5):
  mm=body(f);targets=desired_arm(mm);i=max(0,min(len(keys)-2,next((i-1 for i,k in enumerate(keys) if k['frame']>f),len(keys)-2)));a,b=keys[i:i+2];t=np.clip((f-a['frame'])/(b['frame']-a['frame']),0,1)
  set_arm(np.array(a['controls'])*(1-t)+np.array(b['controls'])*t);controls.validate(rig,setup)
  rows.append({'frame':float(f),'elbow_m':(rig.pose.bones['lowerarm_r'].matrix.translation-targets['lowerarm_r'].translation).length,'wrist_m':(rig.pose.bones['hand_r'].matrix.translation-targets['hand_r'].translation).length})
 results[file]={'worst_elbow_m':max(x['elbow_m'] for x in rows),'worst_wrist_m':max(x['wrist_m'] for x in rows),'checks':rows}
(H/'arm_regression.json').write_text(json.dumps({'coverage':'145 half-frame rig endpoint samples per fit. Original live constraints; render-skin/contact review is separate. No source axial-roll equivalence claimed.','fits':results},indent=2),encoding='utf-8')
print('## same arm diagnostics',[(n,r['worst_elbow_m'],r['worst_wrist_m']) for n,r in results.items()],flush=True)
