"""Run only after actual native sheets, diagnostics and decoded GIF inspection."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));B=json.loads((H/'render_bow_checks.json').read_text(encoding='utf-8'));C=json.loads((H/'shield_contacts.json').read_text(encoding='utf-8'))
assert not (H/'case.json').exists(),'Finish is append-once; preserve the original result'
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256'];assert len(S['saved_half_phase_comparisons'])==289 and len(S['saved_equipped_checks'])==73
assert not C['failed'] and not B['failed_samples']
for p,v in I['dependency_hashes'].items():assert sha(p)==v
for p,v in M['native_png_sha256'].items():assert sha(p)==v
for x in M['outputs']:assert sha(x['file'])==x['sha256']
inspected=M['inspection_sheets']+[str(H/(Path(x['file']).stem+f'_frame{i:02d}.png')) for x in M['outputs'] for i in [0,36,71]]+[str(Path(I['output'])/'diagnostic'/('arms_'+v+'.png')) for v in ['front','right']]
V={'reviewer':'Sol, authoring-agent visual self-review; not independent review','inspected':{p:sha(p) for p in inspected},'observations':'Full native source/candidate timeline sheets and decoded start/mid/end: complete subtle horse/rider loop, more upright head posture, upright attentive lance and raised shield. Original fist preserved; front and side unobstructed arm chain views checked. No rendered horse/pole clipping. Appearance matches protected source under production materials. No claim of real-time native playback or continuous self-contact certification.','author_review':'pending','installed':False}
(H/'visual_review.json').write_text(json.dumps(V,indent=2),encoding='utf-8')
deps=[H/'motion.py',H/'bake.py',H/'render.py',H/'shield_check.py',H/'compose.py',R/'art/hoplite/sprites/sprite_config.json']
# Use each actual imported file captured by native rendering, not a guessed
# location from the inherited multi-directory import path.
resolved=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))['resolved_helpers']
for p,v in resolved.items():assert sha(p)==v
deps += [Path(p) for p in resolved]
case={'status':'READY FOR AUTHOR NATIVE REVIEW','request':I['request'],'source_scene_sha256':I['source_scene_sha256'],'candidate_scene':S['scene'],'candidate_scene_sha256':S['scene_sha256'],'complete_loop_seconds':3.6,'coverage':{'saved_half_phases':289,'equipped_native_phases':73,'shield_chest_horse_samples_source_plus_candidate':len(C['checks']),'detailed_render_bow_phases':len(B['checks']),'native_png_frames':216,'review_views':['game','right','front']},'protected_appearance_and_source_actions':{'meshes':S['original_mesh_count'],'shaders':S['original_shader_count'],'actions':S['original_action_count'],'fingers':40},'dependency_hashes':{str(p):sha(p) for p in deps},'limits':'Representative plain lance/ruddy armor/gold trim only. Native local additive adaptation, not human mounted mocap. Inherited arm/chest guard uses hidden donor skin as a diagnostic proxy; additional shield/chest check selects actual visible armor. Production arms visually inspected separately. Sampled surfaces and native guards, not clinical anatomy or complete continuous collision certification. Saber alert idle, cheer, other palettes/loadouts/export/runtime/install/game remain open.','author_review':'pending','installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
line='\n\nR77 attentive mounted lance idle READY FOR AUTHOR NATIVE REVIEW: separate approved R74 whole3.6s loop with upright head/torso correction, original guarded whole elbow-chain lifts for readier shield/lance. Original seated hips/legs, native horse/cloth/tack, meshes/shaders/source actions,40 original fingers and constraints preserved.289 saved half-phase comparisons,73 saved equipped audits,146 actual shield/chest/horse samples and73 render-only detailed bow checks;216 production native PNGs in game/side/front plus unobstructed arm views and complete relaxed/alert comparison. Exact evidence design_r77/case.json; native author verdict pending. R74 relaxed and R76 gallop approval intact. Saber attentive idle, cheer, other palettes/loadouts, sprites/runtime/game remain open; no installation or desktop/game actions.\n'
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md']:
 with p.open('a',encoding='utf-8') as f:f.write(line)
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol Mameluke R77 RESULT: '+line.strip()+'\n')
boardpath=R/'PROJECT_WORK_ITEMS.json';board=json.loads(boardpath.read_text(encoding='utf-8'));owned=[]
def walk(z):
 if isinstance(z,dict):
  if z.get('id')=='X-MAMELUKE-01':owned.append(z)
  for v in z.values():walk(v)
 elif isinstance(z,list):
  for v in z:walk(v)
walk(board);assert len(owned)==1;owned[0]['evidence']+=' '+line.strip();boardpath.write_text(json.dumps(board,indent=2)+'\n',encoding='utf-8')
print('Exact native self-review recorded; only X-MAMELUKE-01 evidence appended; still open')
