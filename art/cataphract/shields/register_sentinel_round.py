"""Freeze all approved Sentinel round-shield sources for the Cataphract backlog.

This is a source registry, not fitted Cataphract gear or installed sprite art.
Do not open/change the Sentinel scenes or rebuild accepted Cataphract assets.
"""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
registry=R/'art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json'
authority=R/'art/sentinel/CURRENT_REVIEW.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads(registry.read_text());current=json.loads(authority.read_text())
chosen=current['pattern_selection']['chosen'];assert len(chosen)==7
entries=[]
for pattern in rec['patterns']:
 assert pattern['key'] in chosen and not pattern['excluded']
 path=R/'art/sentinel'/pattern['candidate'];assert sha(path)==pattern['candidate_sha256'],path
 entries.append({'key':'sentinel_round/'+pattern['key'],'shape':'sentinel_small_round',
  'pattern':pattern['key'],'source_scene':path.relative_to(R).as_posix(),
  'source_scene_sha256':sha(path),'sentinel_pattern_status':pattern['status'],
  'cataphract_fitting_status':'pending mounted 3D fitting and complete-action review',
  'team_colour':'Preserve Sentinel team field and fixed artwork assignments',
  'atlas_exported':False,'installed':False})
assert set(e['pattern'] for e in entries)==set(chosen)
out={'schema':1,'unit_key':'byzantine:cataphract','author_request_date':'2026-10-03',
 'author_request':'Cataphract can also use the Sentinel small round shield and all its art styles.',
 'source_registry':registry.relative_to(R).as_posix(),'source_registry_sha256':sha(registry),
 'source_authority':authority.relative_to(R).as_posix(),'geometry_family':'Sentinel accepted R10 boss-free small round shield; current seven approved paint scenes',
 'entries':entries,'preserve_existing_kite_variants':True,
 'selection_policy':'Add round shape with its seven eligible patterns to independent saved shield choices; first draw random, consume remaining pool before reshuffle. Preserve weapon, coat and armour cycles.',
 'next_steps':['Isolate board, rim and rear straps/grip from read-only Sentinel sources.',
  'Fit round shield to Cataphract forearm carrier at Sentinel size; review front/side/back and equipped full-action clearance.',
  'Pack isolated gear and verify team/paint masks, then include approved choice in final unit sprite export.',
  'Implement persisted shield variants and deploy with game closed after the complete unit review.'],
 'status':'Requested option sources verified; not fitted, exported or installed'}
(HERE/'sentinel_round_sources.json').write_text(json.dumps(out,indent=2))
print('Verified all seven exact Sentinel shield source scenes; Cataphract fitting queued.')
