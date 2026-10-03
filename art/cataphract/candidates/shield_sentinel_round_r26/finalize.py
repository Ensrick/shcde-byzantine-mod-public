"""Bind delivery sheets to verified inputs and record pending mounted review."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sources=R/'art/cataphract/shields/sentinel_round_sources.json';registry=json.loads(sources.read_text());manifest=json.loads((OUT/'manifest.json').read_text())
rounds=json.loads((OUT/'media_receipt.json').read_text());kites=json.loads((OUT/'kite_media_receipt.json').read_text());checks=json.loads((OUT/'donor_attribute_checks.json').read_text())
assert len(manifest['variants'])==len(checks['variants'])==7
assert len(rounds['views'])==18 and len(kites['views'])==14
assert len({v['key'] for v in kites['views']})==14
for receipt in [rounds,kites]:
 for v in receipt['views']:assert sha(R/v['path'])==v['sha256']
for v in manifest['variants']:
 assert sha(R/v['source_scene'])==v['source_scene_sha256'];assert sha(R/v['scene'])==v['scene_sha256']
assert sha(R/manifest['source'])==manifest['source_sha256']
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text())
for v in catalog['entries']:assert sha(R/v['library'])==v['library_sha256']
paths=['round_mounted.png','round_details.png','round_fit_angles.png','long_kite_mounted.png','almond_kite_mounted.png']
(OUT/'delivery.json').write_text(json.dumps({'shield_options':21,'round_patterns':7,'kite_options':14,'sheets':{p:sha(OUT/p) for p in paths},'renderer':'Actual headless Blender Cycles mounted previews; composition only','author_review':'Round mounted fit pending; earlier kite and Sentinel artwork approvals retained','coverage':'Static preservation and mounted appearance, not complete-action clearance','installed':False},indent=2))
for v in registry['entries']:
 v['cataphract_fitting_status']='R26 static mounted preview ready; author fitting and complete-action reviews pending'
 v['cataphract_mounted_review']='art/cataphract/review/shield_sentinel_round_r26/'
sources.write_text(json.dumps(registry,indent=2)+'\n')
print('Verified 21 options, 32 render hashes, five sheets, unchanged source scenes and libraries.')
