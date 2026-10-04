import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
reviews={}
for folder,count,sheets in [('shield_pointed_r27',10,['comparison.png','variants.png','fit_angles.png']),('shield_white_round_r28',6,['white_patterns.png','mounted.png','blue_team_proof.png'])]:
 out=R/'art/cataphract/review'/folder;manifest=json.loads((out/'manifest.json').read_text());media=json.loads((out/'media_receipt.json').read_text());assert len(media['views'])==count
 for v in media['views']:
  assert sha(R/v['path'])==v['sha256']
  candidate=next(x for x in manifest['variants'] if (x['key']==v['key'] if 'key' in v else x['pattern']==v['pattern']))
  for key in ['scene_sha256','library_sha256']:
   if key in v:assert v[key]==candidate[key],'Media uses an older candidate'
 for v in manifest['variants']:
  for key in ['library','source_library','scene','source_scene']:
   if key in v:assert sha(R/v[key])==v[key+'_sha256']
 delivery={'sheets':{p:sha(out/p) for p in sheets},'rendered_frames':count,'author_review':manifest['author_review'],'installed':False}
 (out/'delivery.json').write_text(json.dumps(delivery,indent=2));reviews[folder]={'manifest':str((out/'manifest.json').relative_to(R)),'review_directory':str(out.relative_to(R)),'status':manifest['author_review']}
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text())
for v in catalog['entries']:assert sha(R/v['library'])==v['library_sha256']
registry_path=R/'art/cataphract/shields/sentinel_round_sources.json';registry=json.loads(registry_path.read_text())
white_manifest=json.loads((R/'art/cataphract/review/shield_white_round_r28/manifest.json').read_text())
for v in registry['entries']:
 assert sha(R/v['source_scene'])==v['source_scene_sha256']
 v['cataphract_fitting_status']='R26 mounted static preview accepted (Excellent, 2026-10-03); complete-action review pending'
 if v['pattern'] in ['flower_border','diamond_ring']:
  candidate=next(x for x in white_manifest['variants'] if x['pattern']==v['pattern']);v['cataphract_palette_candidate']={'color':'white on team field','scene':candidate['scene'],'scene_sha256':candidate['scene_sha256'],'status':'pending R28 white ink review'}
registry_path.write_text(json.dumps(registry,indent=2)+'\n')
(R/'art/cataphract/shields/CURRENT_REVIEW.json').write_text(json.dumps({'date':'2026-10-03','R26':'Mounted 21-option static preview accepted; original kite catalog and Sentinel sources retained','candidates':reviews,'production_catalog_changed':False,'installed':False,'complete_action_and_native_masks':'pending'},indent=2)+'\n')
print('Verified 16 renders, six sheets, preserved original shield assets; candidate reviews recorded.')
