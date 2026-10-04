import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_local_fillet_r31';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((OUT/'manifest.json').read_text());media=json.loads((OUT/'media_receipt.json').read_text());attributes=json.loads((OUT/'attribute_checks.json').read_text());checks=json.loads((OUT/'saved_checks.json').read_text())
assert len(rec['variants'])==len(attributes['variants'])==len(checks['variants'])==7;assert len(media['views'])==10
assert len({(v['key'],v['view']) for v in media['views']})==10
for v in rec['variants']:
 assert sha(R/v['library'])==v['library_sha256'];assert sha(R/v['source_library'])==v['source_library_sha256']
for v in media['views']:
 assert sha(R/v['path'])==v['sha256'];assert v['library_sha256']==next(x for x in rec['variants'] if x['key']==v['key'])['library_sha256']
for v in json.loads((R/'art/cataphract/shields/catalog.json').read_text())['entries']:assert sha(R/v['library'])==v['library_sha256']
paths=['comparison.png','variants.png','fit_angles.png','detail_comparison.png'];(OUT/'delivery.json').write_text(json.dumps({'sheets':{p:sha(OUT/p) for p in paths},'author_review':rec['author_review'],'installed':False,'coverage':'Static shape and material mapping preservation; not complete-action clearance.'},indent=2))
current_path=R/'art/cataphract/shields/CURRENT_REVIEW.json';current=json.loads(current_path.read_text());current['candidates']['shield_straight_tip_r29']['status']='Pointed silhouette retained as baseline; corner correction in R31'
current['candidates']['shield_smooth_shoulder_r30']['status']='Rejected: rounding extends too far; localized fillet in R31'
current['candidates']['shield_local_fillet_r31']={'manifest':str((OUT/'manifest.json').relative_to(R)),'review_directory':str(OUT.relative_to(R)),'status':rec['author_review']};current_path.write_text(json.dumps(current,indent=2)+'\n')
print('Verified seven variants, ten rendered views, preserved originals; R31 review tracked.')
