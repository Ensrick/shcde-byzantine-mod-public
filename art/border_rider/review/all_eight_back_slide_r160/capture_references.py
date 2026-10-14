"""Read-only extraction of approved guides in actual torso coordinates."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
bank=json.loads((O/'inputs.json').read_bytes())['bank'];ref=np.load(P/'_work/body_reference.npz')['points'];(O/'_work').mkdir(exist_ok=True)
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());static=R/r155['candidate'];assert read.sha(static)==r155['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(static));read.frame(691);r0,_,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);np.save(O/'_work/static_torso_rotation.npy',r0)
for index in (3,4):
    row=bank[index];record=json.loads((R/row['record']).read_bytes());scene=R/row['candidate'];assert read.sha(scene)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene));ports=[];bands=[]
    for j,m in enumerate(record['motion']):
        read.frame(691+j*.5);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);guide,_=geo.world(bpy.data.objects[row['prefix']+'_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);ports.append(rot.T@(upper-off))
    yaw=np.array([m['torso_yaw_deg'] for m in record['motion']]);order=np.argsort(yaw);x=yaw[order];p=np.array(ports)[order];group=np.round(x,3);xx=[];pp=[]
    for value in np.unique(group):
        mask=group==value;xx.append(x[mask].mean());pp.append(p[mask].mean(0))
    np.savez_compressed(O/'_work'/('approved_contact_'+str(index)+'.npz'),yaw=np.array(xx),port_local=np.array(pp))
    print('## R160 REFERENCE',index,'torso range',float(yaw.min()),float(yaw.max()),'angle nodes',len(xx),flush=True)
(O/'reference_receipt.json').write_text(json.dumps({'scope':'Read-only torso-local upper-guide curves, grouped by actual unwrapped torso yaw for new carries only. Approved source scenes/media untouched. Not a universal animation or physics solver.','references':[{k:bank[i][k] for k in ('id','candidate','candidate_sha256','record')} for i in (3,4)]},indent=2)+'\n')
