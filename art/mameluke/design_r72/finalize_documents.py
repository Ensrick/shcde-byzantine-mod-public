"""Bind completed native evidence and actual visual notes, never infer approval."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'visual_review.json').read_text())
reports={n:json.loads((H/(n+'.json')).read_text()) for n in ['equipped_saved_checks','render_bow_checks','preservation_checks','kit_fit_checks','framing_checks']}
assert all(r['scene_sha256']==S['sha256'] and not r['failed_samples'] for r in reports.values())
assert M['scene_sha256']==V['scene_sha256']==S['sha256'] and sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
assert V['self_review_status']=='ready for author native review'
assert sha(S['source'])==S['source_sha256'];I=json.loads((H/'intake.json').read_text())
assert all(sha(v['scene'])==v['sha256'] for v in I['sources'].values())
for p,digest in json.loads((H/'recipe_sources.json').read_text()).items():assert sha(p)==digest
dependencies=[H/'check_equipped.py',H/'verify_preservation.py',H/'check_kit_fit.py',H/'render.py',H/'compose.py',H/'plan_kit_path.py',H/'apply_kit_path.py',H.parent/'design_r67/bulk_surface.py',H.parent/'design_r70/grip_contacts.py']
case={'author_request':'Excellent! Next','previous_arrow_approval':'../design_r71/AUTHOR_APPROVAL_2026-10-09.json',
 'source':S['source'],'source_sha256':S['source_sha256'],'lance_kit':I['sources']['lance_kit'],
 'candidate':S['scene'],'candidate_sha256':S['sha256'],'allowed_changes':S['allowed_changes'],
 'frames':S['frames'],'fps':40,'hold_from':193,'lance_release':S['release'],'shield_release':15,
 'source_human_provenance':I['source_provenance'],'equipment_fit':S['floor_fit']['scope'],'hip_kit_planar_path':S['floor_fit']['planned_planar_slide'],
 'checks':{n:{'path':str(H/(n+'.json')),'sha256':sha(H/(n+'.json'))} for n in reports},
 'recipe_inputs_current_sha256':{str(p):sha(p) for p in dependencies},
 'input_capture_limit':'Helper fingerprints recorded at finalization for reproduction; no import-byte instrumentation asserted.',
 'native_visual_review':str(H/'visual_review.json'),'readiness':'READY FOR AUTHOR NATIVE 3D REVIEW; not installed',
 'other_loadouts_palettes':'Pending separate coverage','sprite_export':False,'installed':False,'game_acceptance':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
audit={'reviewer':'Sol, authoring agent self-audit; no independent review','date':'2026-10-09','scene_sha256':S['sha256'],
 'verified':'Exact source hashes, declared corrected sleeve only, original raw assets/material bindings/rest/rig keys; native original action geometry preservation, lance grip/native guards/actual prop-vs-body/floor/hold sweep; licensed render-only bow; whole scabbard support rigidity/floor/contact comparison; timed complete native three-view review.',
 'retained_failures':'Stowed native blade filter omitted; actual late-release hand crossing; pure Z support exceeded35mm; integer attachment drift28.730um; first rigid ground support introduced hilt/glove contacts; simple worldY slide cleared glove but crossed bow case. Original gates retained, corrected recipes/native inputs/logs/reports preserved.',
 'limits':[r.get('limitations',r.get('scope')) for r in reports.values()]+['Full real-time playback not observed by agent; native phase sheets and selected original PNGs inspected. Author shown lance verdict pending.','Hip kit support is bounded rigid fitting, not simulated belt tension; only current ruddy/gold/plain-lance assembly.','No sprite/runtime/install/in-game acceptance.'],
 'author_native_approval':False,'installed':False}
(H/'SELF_AUDIT.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
with (H.parent/'TRACKER.md').open('a',encoding='utf-8') as f:
 f.write('\nR71 shown native arrow saber/shield death is AUTHOR APPROVED2026-10-09: "Excellent! Next"; exact source47c5089f/scene/GIF hashes in design_r71/AUTHOR_APPROVAL_2026-10-09.json. Historical pending receipts remain. R72 ordinary plain-lance death is now READY FOR AUTHOR NATIVE REVIEW: protected approved R70 body/horse/shield/cloth/blood, corrected sleeve and original trim-matched stowed saber, independent release8 and stable corpse hold. Actual dense native gates and complete3-view GIF in design_r72/case.json; bounded intact hip-kit support3degrees/29.944mm plus measured50mm maximum planar path45..73, original shape/materials/relative mount unchanged. Failures and negative evidence retained; other variants/arrow-lance/export/runtime/install/game acceptance remain open.\n')
with (H.parent/'CODEX_HANDOFF_2026-10-07.md').open('a',encoding='utf-8') as f:
 f.write('\n## R72 ordinary lance native review (2026-10-09)\n\nAuthor approves R71 arrow death. R72 is a separate current plain-lance loadout on the unchanged approved R70 fall; use design_r72/case.json and scene_receipt.json, never the retained late-release or integer-grip drafts. Original fists/native guards/cloth/shield/blood protected; original-sized corrected sleeve and stowed saber. Lance releases8; attachment1..7 has native quarter keys;7..8 is free-release interpolation. Whole hip scabbard assembly has bounded rigid support, actual3degrees/29.944mm plus a jointly collision-constrained50mm planar path45..73, no shape/material edits. Retained glove-only shift was rejected for bow-case contact; use apply_kit_path.py, not clear_stowed_hilt.py. Native complete GIF and verified Downloads archive are for author review only. Next after verdict: lance arrow counterpart using approved R71 arrow anchor; remaining ordinary idles/movement/cheer and complete variant/export/runtime delivery still need their own coverage. No game/desktop/install.\n')
print('Bound completed actual native checks and visual review to current own case')
