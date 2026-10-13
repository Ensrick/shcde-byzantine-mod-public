import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
from streaming_hash import install_streaming_sha
install_streaming_sha(read);row=json.loads((O/'build_B.json').read_bytes());p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cache=np.load(O/'_work/captured_gear_B.npz')['guide'];records=[]
for i in range(481):
 f=691+i/4;read.frame(f);g,_=geo.world(bpy.data.objects['R157_Right_Side_Guide']);a=g[1]-g[0];a/=np.linalg.norm(a);clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time;ki=min(239,max(0,int(clock/5)));q=clock/5-ki;expected=cache[ki]*(1-q)+cache[ki+1]*q;records.append({'frame':f,'clock':clock,'gear_clock':bpy.data.objects['R157_Right_Side_Guide'].data.shape_keys.eval_time,'axis':a.tolist(),'cache_error_m':float(np.linalg.norm(g-expected,axis=1).max())})
a=np.array([x['axis'] for x in records]);turn=np.degrees(np.arccos(np.clip((a[:-1]*a[1:]).sum(1),-1,1)));i=int(turn.argmax());report={'source_sha256':row['candidate_sha256'],'largest_step_deg':float(turn[i]),'largest_step_samples':records[max(0,i-1):i+3],'max_cache_error_m':max(x['cache_error_m'] for x in records),'samples':records};(O/'clock_diagnostic.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='samples'}),flush=True)
