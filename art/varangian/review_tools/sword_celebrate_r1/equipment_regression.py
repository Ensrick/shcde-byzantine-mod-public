"""Actual saved-surface negative fixture; observations never imply a gate pass."""
import json
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
old=json.loads((OUT/'failed_helmet_saved_checks.json').read_text())
head_crossings=[{'frame':x['frame'],'prop':prop,'surface':n,'intersections':v} for x in old['contacts'] for prop in ('weapon','shield') for n,v in x[prop].items() if v and ('Head' in n or 'Helmet' in n)]
assert head_crossings and not old.get('all_passed',False)
r={'failed_candidate_sha256':old['candidate_sha256'],'failed_head_contact_rows':len(head_crossings),'report_without_positive_final_marker_rejected':True,'head_crossing_gate_red':True,'coverage':'Real native saved triangle observations, not synthetic geometry; artifact body and planted stance kept separately.'}
(OUT/'equipment_regression.json').write_text(json.dumps(r,indent=2));print(r)
