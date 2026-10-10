"""Freeze actual complete review evidence after native and visual checks."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name):return json.loads((O/name).read_bytes())
def main():
 fit=load('fitting_manifest.json');saved=load('saved_audit.json');pairing=load('independent_pairing.json');render=load('render_manifest.json');layout=load('layout_manifest.json');visual=load('visual_self_review.json')
 assert len(fit['sources'])==len(saved['records'])==len(pairing['records'])==len(render['actions'])==16
 assert saved['all_checks_passed'] and all(not x['crossings'] and not x['horse_crossings'] for x in pairing['records'])
 assert visual['reviewable'] and visual['reviewer']=='Sol (self-review; not independent technical review)'
 for row in fit['sources']:
  for key in ('source','candidate'):assert sha(R/row[key])==row[key+'_sha256']
  assert row['candidate_surface_pairs']==0 and len(row['checks'])==61
 assert len([r for r in render['actions'] if r['complete_action']])==4
 for row in render['actions']:
  assert len(row['frames'])==(122 if row['complete_action'] else 4)
  for f in row['frames']:assert sha(O/f['file'])==f['sha256']
 for row in layout['outputs']:
  assert sha(O/row['file'])==row['sha256']
  if 'decoded_sheet' in row:assert sha(O/row['decoded_sheet'])==row['decoded_sha256']
 sources={r['id']:{'candidate':r['candidate'],'candidate_sha256':r['candidate_sha256'],'receipt':r['id']+'_receipt.json','receipt_sha256':sha(O/(r['id']+'_receipt.json'))} for r in fit['sources']}
 evidence={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.suffix in ('.py','.json','.md','.gif','.jpg') and p.name not in ('review_manifest.json',)}
 result={'schema':'r144-stowed-lance-native-review/1','date':'2026-10-10','status':'PROPOSED — author source review pending','change':'Full 2.76m lance behind rider right shoulder secured by saddle-clock leather loops during bow states; no shooting pose edits.','sources':sources,'evidence':evidence,
  'baseline_matched_shot_horse_surface_pairs':sum(r['baseline_matched_phase_horse_pairs'] for r in fit['sources']),'candidate_matching_surface_pairs':0,
  'whole_action_samples':61*16,'independent_carry_horse_samples':sum(r['independent_carry_horse_pairings'] for r in pairing['records']),'independent_carry_upper_shot_samples':sum(r['independent_upper_lower_pairings'] for r in pairing['records']),
  'original_model_geometry_uv_materials_keys_actions_preserved':True,'fresh_cloth_simulation':False,'remaining':['Author source verdict','Independent lower-layer exporter/equipment ownership changes','Complete accepted horse/shield/facing banks','Native gait/shot compositing and duplicate-rider correction','Final installed horse/gear clearance and live acceptance'],
  'runtime_changes':False,'sprites_exported':False,'installed':False,'game_or_desktop_used':False}
 (O/'review_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
 print('Frozen R144 native review:',len(sources),'sources;',result['independent_carry_upper_shot_samples'],'independent carry/upper-shot samples; pending author verdict')
if __name__=='__main__':main()
