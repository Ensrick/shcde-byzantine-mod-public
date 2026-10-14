"""Read actual source clocks and capture approved attachment surfaces only."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent; R=O.parents[3]; P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
c=json.loads((O/'case.json').read_bytes()); ref=np.load(P/'_work/body_reference.npz')['points']; rows=[]
assert read.sha(R/c['approved_reference'])==c['approved_reference_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/c['approved_reference'])); read.frame(691)
standing_tack=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]; np.savez_compressed(O/'_work/standing_tack.npz',points=standing_tack)
ports=[]; axes=[]; clocks=[]
for j in range(239):
    f=691+j*.5;read.frame(f);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]); guide,_=geo.world(bpy.data.objects['R157_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);ports.append(rot.T@(upper-off));axes.append(axis);clocks.append(float(bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time))
np.savez_compressed(O/'_work/forward_reference.npz',port_local=np.array(ports),axes=np.array(axes),clock=np.array(clocks))
assert read.sha(R/c['source'])==c['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/c['source']))
for f in (691,691.5,706,736,751,781,810,811):
    read.frame(f);rows.append({'frame':f,'clocks':{n:float(bpy.data.objects[n].data.shape_keys.eval_time) for n in ('BR_R89_Chest_Clasp','BR_R89_Display_BR_Tack','BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF') if bpy.data.objects[n].data.shape_keys},'clasp_bounds':geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0].mean(0).tolist(),'tack_bounds':geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0].mean(0).tolist()})
inventory={'source_sha256':c['source_sha256'],'reference_sha256':c['approved_reference_sha256'],'clocks':rows,'visible':[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera],'standing_reference_samples':239,'coverage':'Read-only source observation. No original motion changed.'}
(O/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n');print('## R161 INVENTORY',json.dumps(rows),flush=True)
