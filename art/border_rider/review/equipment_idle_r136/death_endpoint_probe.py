import bpy,sys,json
import numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O));import propagate as fit
rec=json.loads((O/'death_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/rec['candidate']));sc=bpy.context.scene;rows=[]
for f in np.arange(91,101,.5):
 sc.frame_set(int(f),subframe=float(f-int(f)));ct=fit.tree(bpy.data.objects['R136_Case']);tt=fit.tree(bpy.data.objects['BR_R89_Display_BR_Tack']);entry=dict(frame=float(f),clock={n:bpy.data.objects[n].data.shape_keys.eval_time for n in ('R136_Case','R136_Saddle_Strap_1','R136_Saddle_Strap_2','BR_R89_Display_BR_Tack')},gaps={})
 for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
  p=fit.world(bpy.data.objects[n]);entry['gaps'][n]=dict(case=float(ct.find_nearest(p[-4:].mean(0))[3]),saddle=float(tt.find_nearest(p[:4].mean(0))[3]))
 rows.append(entry)
(O/'death_endpoint_probe.json').write_text(json.dumps(rows,indent=2)+'\n');print('## death endpoint worst',max(rows,key=lambda r:max(x['saddle'] for x in r['gaps'].values())),flush=True)
