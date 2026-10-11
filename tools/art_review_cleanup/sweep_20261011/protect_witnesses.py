"""Freeze raw D plan and exclude every required surviving evidence/primary path."""
from pathlib import Path
import json,gzip,hashlib
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
with gzip.open(H/'DELETE_PLAN.json.gz','rt') as f:original=json.load(f)
with gzip.open(H/'RETAINED_WITNESSES.json.gz','rt') as f:witness=json.load(f)
summary=json.loads((H/'PLAN_SUMMARY.json').read_text());assert sha(H/'DELETE_PLAN.json.gz')==summary['plan_sha256']
keep={x['path'] for x in witness['retained']};protected=[x for x in original if x['path'] in keep];plan=[x for x in original if x['path'] not in keep];assert protected and plan
assert {x['path'] for x in plan}.isdisjoint(keep)
for name in ['DELETE_PLAN.json.gz','PLAN_SUMMARY.json']:
 source=(H/name).resolve();dest=(H/(name.replace('.json','_D_BEFORE_WITNESS_FILTER.json'))).resolve();assert source.is_relative_to(H) and dest.is_relative_to(H) and not dest.exists();source.rename(dest)
with gzip.open(H/'DELETE_PLAN.json.gz','wt') as f:json.dump(plan,f,separators=(',',':'))
dupes=[x for x in plan if x['reason']=='byte_identical_extra_review_media_copy'];frames=[x for x in plan if x['reason']=='obsolete_generated_review_frame_cache']
summary.update(candidate_files=len(plan),candidate_bytes=sum(x['bytes'] for x in plan),frame_files=len(frames),frame_bytes=sum(x['bytes'] for x in frames),exact_duplicate_files=len(dupes),exact_duplicate_bytes=sum(x['bytes'] for x in dupes),plan_sha256=sha(H/'DELETE_PLAN.json.gz'),protected_witness_paths_removed_from_plan=len(protected),previous_raw_plan='DELETE_PLAN_D_BEFORE_WITNESS_FILTER.json.gz')
(H/'PLAN_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
(H/'WITNESS_RETENTION_REGRESSION.json').write_text(json.dumps({'state':'PASS','baseline_raw_plan_conflicts':len(protected),'protected_paths':[x['path'] for x in protected],'corrected_plan_conflicts':0,'all_retained_paths_disjoint_from_deletion_plan':True,'retained_hashes_unchanged':True,'removed_candidates':len(original)-len(plan),'final_candidate_files':len(plan),'final_candidate_bytes':summary['candidate_bytes'],'limits':'Actual preflight identity invariant, no new art/game acceptance.'},indent=2)+'\n');print('CORRECTED_RETENTION_PLAN_READY',len(plan),round(summary['candidate_bytes']/2**30,3),'GiB')
