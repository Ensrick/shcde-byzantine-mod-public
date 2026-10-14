"""Capture each approved standing attachment trajectory without changing its scene."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
bank=json.loads((O/'inputs.json').read_bytes())['bank'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
old=R/'art/border_rider/review/moving_back_slide_r161/_work/standing_tack.npz';np.savez_compressed(O/'_work/standing_tack.npz',points=np.load(old)['points'])
for row in bank[1:]:
    source=R/row['approved_reference'];assert read.sha(source)==row['approved_reference_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));ports=[];clocks=[]
    for j in range(239):
        read.frame(691+j*.5);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);guide,_=geo.world(bpy.data.objects[row['reference_prefix']+'_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);ports.append(rot.T@(upper-off));clocks.append(float(bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time))
    assert np.max(abs(np.array(clocks)-np.arange(239)*5))<.001
    dest=O/'_work'/('standing_reference_'+str(row['index'])+'.npz');np.savez_compressed(dest,port_local=np.array(ports),clock=np.array(clocks));records.append({'id':row['id'],'reference':row['approved_reference'],'reference_sha256':row['approved_reference_sha256'],'samples':239,'captured':dest.relative_to(O).as_posix(),'captured_sha256':read.sha(dest)});print('## R162 REFERENCE',row['id'],flush=True)
(O/'reference_receipt.json').write_text(json.dumps({'references':records,'meaning':'Actual approved direction-matched local attachment path; original actor/hands/horse untouched. Moving saddle still measured on each new phase.'},indent=2)+'\n')
