"""Compare audition reconstruction against the actual saved node geometry."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion as cm
from fit_motion import sample
from refine_d import base
raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];ref=np.load(P/'_work/body_reference.npz')['points'];out=[]
for row in json.loads((O/'fitting_manifest_c.json').read_bytes())['sources']:
    path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
    for f in (694,767,809,810,810.5,811):
        read.frame(f);surface,n=sample(row['contact']);mount=surface+n*row['contact']['offset_m'];cur,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,cur);axis,below=base(row['path'],f);axis=rot@axis;bottom=mount-axis*below;pred=cm.lance_points(local,axis,bottom);actual,_=geo.world(bpy.data.objects[row['new_parts'][0]]);q,_=geo.world(bpy.data.objects[row['guide']]);clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys
        item={'id':row['id'],'frame':f,'source_clock':clock.eval_time,'guide_clock':bpy.data.objects[row['guide']].data.shape_keys.eval_time,'max_model_vs_actual_m':float(np.linalg.norm(pred-actual,axis=1).max()),'guide_bottom_error_m':float(np.linalg.norm(q[0]-bottom)),'guide_axis_error':float(np.linalg.norm((q[1]-q[0])-axis))};out.append(item);print('## R150 AGREEMENT',item,flush=True)
(O/'native_agreement_c.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
