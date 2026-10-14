"""Freeze all eight standing shots and the exact new author approval."""
import hashlib,json,subprocess,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
inputs=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes())
labels=['Forward','Forward right','Right','Rear right','Rear (left turn)','Rear left','Left','Forward left']
approved={
0:('art/border_rider/review/back_slide_r157/build_C_portable.json','R157','art/border_rider/review/back_slide_r157/native_render_C.json'),
3:('art/border_rider/review/far_right_clearance_r159/build_D_portable.json','R159','art/border_rider/review/far_right_clearance_r159/native_render_D.json'),
4:('art/border_rider/review/directional_back_slide_r158/build_standing_aim_4_D_portable.json','R158','art/border_rider/review/directional_back_slide_r158/native_render_standing_aim_4_D.json')}
bank=[]
for i,label in enumerate(labels):
    a=next(x for x in inputs['actions'] if x['id']=='standing_aim_'+str(i))
    assert sha(R/a['candidate'])==a['candidate_sha256']
    row={'index':i,'id':a['id'],'label':label,'original':a['candidate'],'original_sha256':a['candidate_sha256'],'approved_lance_motion':i in approved,'valid_frame_range':[691,810],'fps':30}
    if i in approved:
        record,prefix,native=approved[i];v=json.loads((R/record).read_bytes())
        assert sha(R/v['candidate'])==v['candidate_sha256']
        row.update(candidate=v['candidate'],candidate_sha256=v['candidate_sha256'],record=record,prefix=prefix,native_render=native,native_render_sha256=sha(R/native))
    else:row.update(reference_aim=3 if i in (1,2) else 4,candidate='_work/Border_Rider_standing_aim_'+str(i)+'_R160A.blend',prefix='R160_'+str(i))
    bank.append(row)
source=bank[3];shown='art/border_rider/review/far_right_clearance_r159/standing_aim_3_close_D.gif'
approval={'date':'2026-10-13','author_verbatim':"Good, let's keep that. Let's review all 8",'status':'3D-APPROVED shown complete stationary far-right lance placement/sliding only','scope':'Shown standing_aim_3 R159D carried-lance motion/placement. Preserve previous forward and rear-left approvals; all-eight review remains separate.','candidate':source['candidate'],'candidate_sha256':source['candidate_sha256'],'candidate_commit':subprocess.check_output(['git','-C',str(R),'rev-parse','4079a68984']).decode().strip(),'shown_media':{shown:sha(R/shown)},'preview_manifest':'art/border_rider/review/far_right_clearance_r159/review_manifest.json','preview_manifest_sha256':sha(R/'art/border_rider/review/far_right_clearance_r159/review_manifest.json'),'strict_contact_pass':False,'active_source':False,'installed':False,'remaining':['Recorded sling/cape/gear contacts','Other aims/riding/clocks/variants/layers/joins/export/runtime/install/live QA'],'unit_owner':'Claude; dated author verdict recorded by Sol'}
(O/'approval_R159.json').write_text(json.dumps(approval,indent=2)+'\n')
(O/'inputs.json').write_text(json.dumps({'scope':'Eight relative stationary aiming directions with original horse facing retained; source review only. Three approved sources unchanged, five new carries use approved reference back-slide in the actual torso frame.','bank':bank,'preserved':'All original actor/horse/fist/UV/material/action/visibility data. Original cape retained.','installed':False,'active_source':False,'estimated_new_scene_and_backup_bytes':700_000_000,'free_bytes_before':shutil.disk_usage(O).free},indent=2)+'\n')
print('Frozen eight standing aims; recorded exact R159D approval. Disk free GiB',round(shutil.disk_usage(O).free/2**30,1))
