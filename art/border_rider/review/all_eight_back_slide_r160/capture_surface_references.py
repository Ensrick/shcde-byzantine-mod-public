"""Use actual selected torso surface for turn angle, clasp only for attachment frame."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/back_slide_r157')]
import inspect_fitting as read,geometry_reader as geo,body_frame,torso_hull
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
bank=json.loads((O/'inputs.json').read_bytes())['bank'];ref=np.load(P/'_work/body_reference.npz')['points']
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());static=R/r155['candidate'];assert read.sha(static)==r155['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(static));read.frame(691);surface,_=torso_hull.hull(bpy.data.objects,geo.world,np.eye(3),np.zeros(3));np.savez_compressed(O/'_work/static_torso_surface.npz',points=surface);rows=[]
for index in (3,4):
    row=bank[index];scene=R/row['candidate'];assert read.sha(scene)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene));ports=[];yaws=[];previous=None;fit_errors=[]
    for j in range(239):
        read.frame(691+j*.5);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);actual,_=torso_hull.hull(bpy.data.objects,geo.world,np.eye(3),np.zeros(3));assert actual.shape==surface.shape;turn,_,error=body_frame.fit(surface,actual);yaw=math.degrees(math.atan2(turn[1,0],turn[0,0]))
        if previous is not None:yaw=previous+(yaw-previous+180)%360-180
        previous=yaw;yaws.append(yaw);fit_errors.append(error);guide,_=geo.world(bpy.data.objects[row['prefix']+'_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);ports.append(rot.T@(upper-off))
    yaws=np.array(yaws);order=np.argsort(yaws);x=yaws[order];p=np.array(ports)[order];group=np.round(x,3);xx=[];pp=[]
    for value in np.unique(group):
        mask=group==value;xx.append(x[mask].mean());pp.append(p[mask].mean(0))
    np.savez_compressed(O/'_work'/('approved_surface_contact_'+str(index)+'.npz'),yaw=np.array(xx),port_local=np.array(pp))
    rows.append({'id':row['id'],'candidate_sha256':row['candidate_sha256'],'selected_torso_vertices':len(surface),'surface_yaw_range':[float(yaws.min()),float(yaws.max())],'largest_nonrigid_fit_residual_m':max(fit_errors),'meaning':'Turn indicator derived from actual torso surface; garment/spine is not rigid. Attachment remains in actual clasp coordinates; full saved geometry tests required.'})
    print('## R160 SURFACE REFERENCE',index,'yaw range',rows[-1]['surface_yaw_range'],flush=True)
(O/'surface_reference_receipt.json').write_text(json.dumps({'references':rows,'finding':'Clasp Euler yaw alone is not a portable motion parameter: approved rear shot has range-57..48 while its visual aim is rear. Use corresponded torso surface as turn indicator, retaining exact approved source assemblies. Numeric geometry/pixels still required.'},indent=2)+'\n')
