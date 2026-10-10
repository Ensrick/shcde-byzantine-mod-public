"""Append-once final evidence; execute only after actual visual self-review."""
from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));B=json.loads((H/'render_bow_checks.json').read_text(encoding='utf-8'));C=json.loads((H/'shield_contacts.json').read_text(encoding='utf-8'));A=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
assert not (H/'case.json').exists() and not (H/'visual_review.json').exists()
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256']==A['scene_sha256']
assert sha(I['source_scene'])==I['source_scene_sha256'] and sha(I['attentive_posture_reference'])==I['attentive_posture_reference_sha256']
assert len(S['saved_half_phase_comparisons'])==289 and len(S['saved_equipped_checks'])==73
assert len(A['render_pose_checks'])==216 and len(M['native_png_sha256'])==216 and len(C['checks'])==146 and len(B['checks'])==73
assert not any(r['failed'] for r in S['saved_equipped_checks']) and not C['failed'] and not B['failed_samples']
private=R/'art/shared_gear/recurve_bow/_source/prepared'
assert sha(private/'recurve_bow.blend')==B['private_bow_source_sha256'] and sha(private/'recurve_bow.json')==B['private_bow_data_sha256']
for p,v in I['dependency_hashes'].items():assert sha(p)==v
for p,v in M['native_png_sha256'].items():assert sha(p)==v
for x in M['outputs']:assert sha(x['file'])==x['sha256']
review=json.loads((H/'inspection_notes.json').read_text(encoding='utf-8'));assert review['actually_inspected'] and review['candidate_scene_sha256']==S['scene_sha256']
inspected=M['inspection_sheets']+[str(H/(Path(x['file']).stem+f'_frame{i:02d}.png')) for x in M['outputs'] for i in [0,36,71]]+[str(Path(I['output'])/'diagnostic'/('arms_'+v+'.png')) for v in ['front','right']]
assert set(inspected).issubset(set(review['inspected'])),'Missing complete native visual review'
V={'reviewer':'Sol, authoring-agent visual self-review; not independent','inspected':{p:sha(p) for p in inspected},'observations':review['observations'],'author_review':'pending','installed':False}
(H/'visual_review.json').write_text(json.dumps(V,indent=2),encoding='utf-8')
deps=[H/'motion.py',H/'bake.py',H/'render.py',H/'shield_check.py',H/'compose.py',R/'art/hoplite/sprites/sprite_config.json']
for p,v in A['resolved_helpers'].items():assert sha(p)==v
deps += [Path(p) for p in A['resolved_helpers']]
case={'status':'READY FOR AUTHOR NATIVE REVIEW','request':I['request'],'source_scene_sha256':I['source_scene_sha256'],'approved_lance_posture_sha256':I['attentive_posture_reference_sha256'],'candidate_scene':S['scene'],'candidate_scene_sha256':S['scene_sha256'],'complete_loop_seconds':3.6,'coverage':{'saved_half_phases':289,'equipped_native_phases':73,'shield_chest_horse_samples_source_plus_candidate':len(C['checks']),'detailed_render_bow_phases':len(B['checks']),'native_png_frames':216,'review_views':['game','right','front']},'protected_appearance_and_source_actions':{'meshes':S['original_mesh_count'],'shaders':S['original_shader_count'],'actions':S['original_action_count'],'fingers':40,'source_visibility_parents_modifiers':True},'dependency_hashes':{str(p):sha(p) for p in deps},'limits':'Representative saber/ruddy armor/gold trim only. Native additive adaptation of complete original mounted loop, not human rider mocap. Inherited right arm guard uses hidden donor geometry as diagnostic proxy. Additional shield check selects current visible armor/horse; production arm images reviewed separately. Sampled surfaces/native limits, not clinical anatomy or continuous full self-contact certification. Cheer, remaining appearances/loadout banks, sprites/runtime/game remain open.','author_review':'pending','installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
line='R78 attentive mounted SABER idle READY FOR AUTHOR NATIVE REVIEW: separate complete R74 approved saber loop with approved R77 torso/neck/whole-elbow posture deltas; intact original right palm mount, all40 original fingers, constraints, hips/legs, horse/tack/saddle, original meshes/shaders/actions/visibility preserved.289 actual saved half-phase comparisons,73 equipped saber audits,146 actual visible shield/chest/horse samples,73 render-only detailed bow samples;216 production native PNGs in game/right/front plus full relaxed/alert comparison and unobstructed arm diagnostics. Exact evidence owning design_r78/case.json. Native author verdict pending. R74 relaxed/R76 gallop/R77 lance approvals remain. Cheer, other appearances/loadout banks, sprites/runtime/install/game remain open. No desktop/game/installation changes.'
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md']:
 with p.open('a',encoding='utf-8') as f:f.write('\n\n'+line+'\n')
def find(z):
 if isinstance(z,dict):
  if z.get('id')=='X-MAMELUKE-01':return z
  for v in z.values():
   q=find(v)
   if q is not None:return q
 elif isinstance(z,list):
  for v in z:
   q=find(v)
   if q is not None:return q
 return None
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=find(before);assert owned
start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence']
new=raw[:field]+json.dumps(old+' '+line,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);find(expected)['evidence']+=' '+line;assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent edit; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol Mameluke R78 RESULT: '+line+'\n')
for args in [['--render'],[]]:subprocess.run([sys.executable,str(R/'tools/project_work_items.py')]+args,cwd=R,check=True)
print('Exact native self-review recorded; only owned evidence appended; author review pending.')
