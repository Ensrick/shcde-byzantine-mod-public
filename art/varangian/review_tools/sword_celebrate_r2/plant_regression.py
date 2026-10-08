"""Same actual saved-sole gate on the retained failed body and new body."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
baseline='--baseline' in sys.argv
report=OUT/('failed_unplanted_body_only_checks.json' if baseline else 'body_checks.json')
r=json.loads(report.read_text());p=OUT/'Failed_Unplanted_Celebration_Body.blend' if baseline else OUT/json.loads((OUT/'manifest.json').read_text())['candidate']
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']
assert r['actual_boot_vertex_count']>0 and all(n>0 for n in r['nonempty_sole_samples'].values())
worst=max(max(x['sole_vertical_change_m'].values()) for x in r['rows'] if 'sole_vertical_change_m' in x)
rec={'candidate_sha256':r['candidate_sha256'],'actual_mesh':r['actual_boot_mesh'],'observed_max_sole_vertical_change_m':worst,'threshold_m':.004,'passed':worst<.004,'sample_count':sum('sole_vertical_change_m' in x for x in r['rows']),'scope':'Action-specific source stance preservation at all native integer body poses; not continuous contact or universal anatomy.'}
(OUT/('plant_regression_red.json' if baseline else 'plant_regression.json')).write_text(json.dumps(rec,indent=2));print(rec)
assert rec['passed'],'Planted-sole regression fails'
