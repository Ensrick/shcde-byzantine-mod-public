"""Seal observed views only after actual multi-angle image inspection."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=read(H/'checks.json');saved=read(H/'saved_verification.json');finish=read(H/'finish_receipt.json');media=read(H/'media_receipt.json');comparison=read(H/'source_comparison.json')
bad={k for k,v in checks['variants'].items() if v['crossing_phases']};assert len(bad)==9 and all(k.startswith('almond_kite/') for k in bad)
assert not checks['native_visible_shield_baseline'] and all(v['samples']==201 for v in checks['variants'].values())
assert all(len(checks['variants'][k]['crossing_phases'])==22 for k in bad)
assert saved['all_native_evaluated_signatures_exact'] and saved['shield_surface_samples']==7839
assert len(finish['sheets'])==13 and sum(x['native_views'] for x in finish['sheets'])==197
assert all(sha(H/x['path'])==x['sha256'] for x in finish['sheets']+finish['media']+media['clips'])
assert all(x['decoded_frames']==25 and x['duration_seconds']==2.5 for x in media['clips'])
assert comparison['matching_phase_counts_by_shared_object']['AnimalArmature']==201 and comparison['matching_phase_counts_by_shared_object']['Cataphract_Shield']==22
review={'reviewer':'Sol / ChatGPT Codex, single-agent self-review, not independent review','status':'DIAGNOSTIC_FAILURE_SELF_REVIEWED_NO_PROMOTION','contact_gate':'FAILED_NINE_TEARDROP_STYLES','author_review':'PENDING','native_views_inspected':197,'actual_sheets_inspected':finish['sheets'],'complete_motion_views':6,'native_phase_coverage':'25 phases per motion view,0..96 steps4;201 integer/half checks0..100 including endpoint recovery','observations':[
'All six native complete downward-action phase sheets inspected, including preparation, downward drive and recovery; actor, horse, armor, lance and native cape/plume movement preserved.',
'All16 styles inspected on the actual current native actor, quarter/rear32 views; no old donor actor or shader replacement.',
'Both shield families inspected close at phases0/16 from front/left/rear. Original closed fists remain intact; preserved source/package handle offsets do not establish positive palm/strap contact.',
'Three targeted native phase13 views inspect the worst measured crossing interval. Observations of the actual rendered failure are recorded separately in visual_observations.json before sealing.',
'Nine teardrop styles have22 sampled crossing phases spanning7..19 against native horse head/body, face/poll/throat armor, bridle and reins. Not every half phase inside that envelope crosses; exact samples remain in checks.json. Painted patterns share the shape and cannot repair its path.',
'All seven small round styles and the original source round have zero measured narrow-phase crossings over201 phases; source-calibrated left-elbow hinge and original arm controls retained.',
'Original R93/R94 horse skeleton and head/tack evaluated surfaces match at201 phases, but shield carrier matrices match at only22. Whole-action equipment checks remain action-specific.',
'Source secondary motion, original materials/UVs and round rear motif retained. No new cloth, pose or strap repair.'
], 'protected_source':{'path':checks['source'],'sha256':checks['source_sha256']},'candidate':{'path':checks['candidate'],'sha256':checks['candidate_sha256']},'limits':[
'Finite surface crossings, no continuous/contained contact or universal anatomy certification.',
'All33 protected evaluated actor surfaces, both rigs and carrier/weapon matrices preserved at201 phases before/after append and fresh reopen.',
'No original hidden full catalog in R94 downward; frozen carrier-local geometry plus exact R100 raw/library signatures checked. Maximum world-coordinate-component error0.277679243micrometres; mount matrix difference mixes rotation/translation units.',
'Original R94 shown small-round approval intact; teardrop downward combination BLOCKED, R103 failure untouched.',
'No new gear author approval, sprite bank, routing, install/game acceptance or R97/R98 decision.'
]}
observed=read(H/'visual_observations.json');assert observed['native_views_inspected']==197 and observed['contact_failure_visually_confirmed'] is True
review['visual_observations']=observed
(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf8')
(H/'progress.json').write_text(json.dumps({'stage':'downward_lance_shield_diagnostic_self_reviewed_blocked','job':None,'owner':'Cataphract Sol R104','completed':['16 styles/201 phases measured','Original and fresh saved actor fidelity exact','197 native views/13 sheets self-reviewed','Two complete2.5sec single-finish MP4s decoded','Native authority and cross-action source comparison checked'],'blocked':['Nine teardrop styles cross horse head/neck/tack in early downward lance; no approved repair'],'pending':['Author equipment review and separate contact correction','Independent remaining action/loadout coverage; R97/R98 decisions pending'],'delivery_receipts':['backup_manifest.json when verified','_work/commit_receipt.json when owned commit completes'],'installed':False},indent=2)+'\n',encoding='utf8')
p=H/'recipe_manifest.json';recipe=read(p);post=[H/n for n in ['run.ps1','finish.py','media.py','summarize_contacts.py','compare_actions.py','finalize.py','backup.py','prepare_record.py']];recipe['post_render_tools']={x.relative_to(R).as_posix():sha(x) for x in post};recipe['comparison_inputs']=comparison['source_signature_files'];assert all(sha(R/k)==v for k,v in recipe['comparison_inputs'].items());p.write_text(json.dumps(recipe,indent=2)+'\n',encoding='utf8')
print('R104197 native views self-reviewed; downward teardrop contact gate FAILED; no promotion.')
