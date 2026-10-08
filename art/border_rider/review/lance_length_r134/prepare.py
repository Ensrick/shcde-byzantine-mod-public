"""Bind immutable current sources and author approval before the equipment edit."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent; R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads((R/p).read_text())
def emit(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
ride=read('art/border_rider/review/lance_riding_r133/review_manifest.json')
approval={'date':'2026-10-08','verdict':'The animation looks good','status':'3D-APPROVED','source_commit':'e672257539b458f4107edc8233b62923e5995a2e','scope':'Shown R133 spear-and-shield riding motion in its existing equipped scene. Lance length is a separate requested change; other actions/facings/variants, export and game acceptance remain open.','manifest':'art/border_rider/review/lance_riding_r133/review_manifest.json','manifest_sha256':sha(R/'art/border_rider/review/lance_riding_r133/review_manifest.json'),'scene':ride['final_scene'],'scene_sha256':ride['final_scene_sha256'],'installed':False}
emit(R/'art/border_rider/review/lance_riding_r133/approval.json',approval)
inputs=[{'id':'riding','source':ride['final_scene'],'source_sha256':ride['final_scene_sha256']}, {'id':'riding_native','source':'art/border_rider/review/lance_riding_r133/_work/Border_Rider_Lance_Ready_Gallop_R133C_Native.blend','source_sha256':'bf33767fdf6de1b72f5277411f4c6c6e57642ad094f0dfb9d137e08ffe325552'}]
for k,a in read('art/border_rider/review/head_target_r130/approval.json')['actions'].items():
 for label in ('candidate','native_candidate'):
  inputs.append({'id':k+('_native' if label.startswith('native') else ''),'source':a[label],'source_sha256':a[label+'_sha256']})
case=read('art/border_rider/review/empty_case_r131/review_manifest.json')
inputs.append({'id':'standing_shot','source':'art/border_rider/review/empty_case_r131/_work/Border_Rider_Standing_Shot_Empty_Case_R131.blend','source_sha256':'c45d164a148e0ca5d74da44fa04defe20cf1fda360197d3fa8b2bc2ca46350eb'})
for k,p in [('bow_riding','art/border_rider/review/cape_gallop_r109/riding_loop_receipt.json'),('relaxed','art/border_rider/review/cape_idle_r111/idle_loop_receipt.json'),('selected','art/border_rider/review/cape_stance_r110/stationary_loop_receipt.json'),('cheer','art/border_rider/review/bow_case_r122/cheer_r112_receipt.json'),('death','art/border_rider/review/bow_case_r122/death_r114_receipt.json'),('arrow_death','art/border_rider/review/bow_case_r122/arrow_death_r115_receipt.json')]:
 a=read(p);inputs.append({'id':k,'source':Path(a['candidate']).as_posix(),'source_sha256':a['candidate_sha256']})
for a in inputs:
 p=Path(a['source']);p=p if p.is_absolute() else R/p
 a['source']=p.relative_to(R).as_posix();assert sha(p)==a['source_sha256'],a['id']
emit(O/'inputs.json',inputs)
print('Bound',len(inputs),'current scenes; R133 motion approval recorded')
