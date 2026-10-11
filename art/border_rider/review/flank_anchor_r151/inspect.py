import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import inspect_fitting as read,geometry_reader as geo,body_frame,fit_motion
bank=json.loads((R/'art/border_rider/review/right_shoulder_carry_r150/fitting_manifest_g.json').read_bytes())
ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
for row in bank['sources']:
    src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
    tack=bpy.data.objects['BR_R89_Display_BR_Tack'];tref,_=geo.world(tack);horse=bpy.data.objects['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF'];hr,_=geo.world(horse)
    np.savez_compressed(O/('_work/'+row['id']+'_tack.npz'),points=tref)
    poses=[]
    for f in range(691,812,10):
        read.frame(f);cur,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,cur);surface,n=fit_motion.sample(row['contact']);tp,_=geo.world(tack);tr,to,te=body_frame.fit(tref,tp);hp,_=geo.world(horse)
        poses.append({'frame':f,'yaw_deg':float(np.degrees(np.arctan2(rot[1,0],rot[0,0]))),'body_rot':rot.tolist(),'body_off':off.tolist(),'contact':(surface+n*.038).tolist(),'horse_bounds':[hp.min(0).tolist(),hp.max(0).tolist()],'saddle_rot':tr.tolist(),'saddle_off':to.tolist(),'saddle_fit_error':te})
    records.append({'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'contact_region':row['contact'],'poses':poses,'horse_rest_bounds':[hr.min(0).tolist(),hr.max(0).tolist()]})
(O/'anatomy.json').write_text(json.dumps({'records':records},indent=2)+'\n',encoding='utf-8')
print('## R151 ANATOMY',[(r['id'],[(p['frame'],round(p['yaw_deg'],1),[round(v,2) for v in p['contact']]) for p in r['poses']]) for r in records],flush=True)
