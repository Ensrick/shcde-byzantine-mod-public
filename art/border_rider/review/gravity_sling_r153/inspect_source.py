import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/shoulder_sling_r146')]
import inspect_fitting as read,geometry_reader as geo,body_frame
ref=np.load(R/'art/border_rider/review/shoulder_sling_r146/_work/body_reference.npz')['points']
bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());rows=[]
for row in bank['actions']:
 if not row['id'].startswith('standing_aim'):continue
 src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));ys=[]
 for f in (691,721,751,781,801):
  read.frame(f);p,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,p);ys.append([f,float(np.degrees(np.arctan2(rot[1,0],rot[0,0]))),res])
 rows.append({'id':row['id'],'source':row['candidate'],'sha256':read.sha(src),'yaw_samples':ys})
 print('## AIM',row['id'],ys,flush=True)
(O/'aim_inventory.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
