"""Bind the native review package to completed checks and actual visual notes."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'saved_checks.json').read_text());M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'visual_review.json').read_text());B=json.loads((H/'render_bow_checks.json').read_text());F=json.loads((H/'whole_arrow_floor_checks.json').read_text())
assert all(x['scene_sha256']==S['sha256'] for x in [C,M,V,B,F])
assert not C['failed_samples'] and not B['failed_samples'] and not F['failures'] and V['self_review_status']=='ready for author native review'
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
case={'author_request':'Excellent! Next arrow!','source':S['source'],'source_sha256':S['source_sha256'],'source_approval':S['source_approval'],
 'candidate':S['scene'],'candidate_sha256':S['sha256'],'allowed_changes':S['allowed_changes'],'action':{'frames':S['frames'],'fps':40,'corpse_hold_from':193},
 'coverage':{'protected_native_half_phases_per_scene':C['protected_samples_per_scene'],'arrow_quarter_phases':C['arrow_samples'],'whole_rigid_arrow_floor_phases':F['samples'],'render_only_bow_phases':B['samples'],'complete_native_fall_views':3,'native_rendered_phases_per_view':97},
 'visual_review':'visual_review.json','protected_source_unchanged':sha(S['source'])==S['source_sha256'],
 'readiness':'Native 3D review ready; author arrow verdict pending','ordinary_lance_death':'separate pending coverage','sprite_export':False,'installed':False,'game_acceptance':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
with (H/'README.md').open('a',encoding='utf-8') as f:
 f.write(f'\n## Completed review candidate\n\nThe saved arrow scene is hash-bound in `scene_receipt.json`. All {C["protected_samples_per_scene"]} source/candidate half-phases preserve the original visible surfaces and native rigs; all original raw meshes/UVs/weights/shape keys, rest rigs, materials/bindings and existing action keys compare equal. The arrow passes {C["arrow_samples"]} quarter-phase attachment, actual-crossing-position, exposed-floor and corpse-hold checks. The actual local render-only bow passes {B["samples"]} arrow/released-prop/floor phases. Full native three-view review contains97 newly rendered fall/settle phases per view and the one-second fixed corpse hold. Exact visual coverage/limitations are in `visual_review.json`; author arrow approval remains pending. No deployment.\n')
with (H.parent/'TRACKER.md').open('a',encoding='utf-8') as f:
 f.write(f'\nR71 arrow candidate is **READY FOR AUTHOR NATIVE REVIEW**: same approved R70 fall with native-sized donor arrow embedded in horse front barding. {C["protected_samples_per_scene"]} protected actual source/candidate phases; {C["arrow_samples"]} quarter-phase arrow contact/attachment/floor/hold checks; {B["samples"]} actual render-only bow checks;97 native phases across each of3 views. Exact scene/media hashes, failed-fitting/classification evidence and causal reins RED/GREEN retained in design_r71. Shown palette/loadout only; no author arrow verdict, ordinary lance death coverage, sprites or installation inferred.\n')
with (H.parent/'CODEX_HANDOFF_2026-10-07.md').open('a',encoding='utf-8') as f:
 f.write('\n## R71 arrow review handoff (2026-10-09)\n\nR70 shown ordinary saber/shield death is author-approved. R71 same fall plus horse arrow is native-review-ready; use `design_r71/case.json`, `scene_receipt.json`, `visual_review.json`, full GIF and verified Downloads checkpoint. Current arrow scene is the separately saved Outward review, not the earlier rejected candidate. Preserve both source and actual failure evidence. Await the author arrow verdict before any export; ordinary lance death still needs separate equipment/prop-drop coverage. No game/install/runtime changes.\n')
audit={'reviewer':'Sol, authoring agent self-audit; no independent review','date':'2026-10-09','scene_sha256':S['sha256'],
 'request_met':'Complete separate mounted arrow death using existing donor-sized horse arrow; native three-angle timed review and held final corpse.',
 'protected':'Byte-identical approved source; all existing raw assets/materials/rest/action keys and sampled original native visible geometry/rig poses compare equal.',
 'failures':'Actual first forward-lean reins collision; long shaft-face contact misclassification; slow incomplete probe. Exact scenes/recipes/checks/logs retained. Actual contact-position diagnostics reproduce initial reins failure and corrected clear fixture.',
 'limits':[C['limitations'],B['scope'],'Native sheets inspected; real-time clip playback not observed by agent. User 3D verdict pending.','One shown armor/team palette and saber loadout; no ordinary lance death coverage or sprite/runtime/game acceptance.'],
 'installed':False,'author_arrow_approval':False}
(H/'SELF_AUDIT.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
print('Bound completed native checks/media/visual review to case and own handoff')
