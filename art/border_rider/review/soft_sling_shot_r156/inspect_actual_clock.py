import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
from streaming_hash import install_streaming_sha
install_streaming_sha(read);row=json.loads((O/'build_B.json').read_bytes());p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cache=np.load(O/'_work/captured_gear_B.npz');records=[]
for f in (691,751,782.5,782.75,783,786,786.25,786.5,810,811):
 read.frame(f);g,_=geo.world(bpy.data.objects['R156_Right_Side_Guide']);i=(f-691)*2;a=min(int(i),239);q=i-a;expected=cache['guide'][a]*(1-q)+cache['guide'][a+1]*q;axis=g[1]-g[0];axis/=np.linalg.norm(axis);clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time;records.append({'frame':f,'actor_clock':clock,'expected_linear_clock':(f-691)*10,'gear_clock':bpy.data.objects['R156_Right_Side_Guide'].data.shape_keys.eval_time,'guide_error_m':float(np.linalg.norm(g-expected,axis=1).max()),'actual_axis':axis.tolist()})
(O/'actual_clock_probe_B.json').write_text(json.dumps({'source_sha256':row['candidate_sha256'],'samples':records},indent=2)+'\n',encoding='utf-8');print(json.dumps(records),flush=True)
