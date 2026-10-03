# Sentinel continuous bow review R23

Current candidate: `Sentinel_Continuous_Bow_R23.blend`, action of the same name. **Author review pending.** The native scene stays clean; downloaded equipment is assembled only in RAM for the equipped preview. Requires the local dressing/fixed-string adapter; not yet a game-carrier export.

Read CONTRACT.md for the new research, reference provenance, observations, edit scope and rejected attempts. R22 is an immutable spatial/preservation checkpoint, rejected for smoothness. KayKit's original ranged clips were completely sampled and visually auditioned but rejected as archery donors. World Archery human phase photos inform the connected draw/release/follow-through; no watched-video or exact archery mocap claim.

Original source audition: `tools/animation.ps1 render --source kaykit_knight --actions 2H_Ranged_Shooting 1H_Ranged_Shooting --loadout sword_only --out art/reference_workflow/cases/sentinel-bow-continuity-r23/reference_kaykit --sample-fps 12 --size 256`. Then workspace Python `reference_sheet.py` creates complete sampled source strips. The loadout is a diagnostic proxy and is explicitly a mismatch; no bow donor is claimed.

The full action now has200 native samples at60fps across3.3167s, including retrieval, step, nocking, whole-body draw, release, follow-through, lowering and exact return. Review GIFs sample native motion at30fps; their10ms timing quantization is audited in media_audit.json. Bow/string geometry is solved from the nock at every evaluated sample using the existing fixed string lengths. The wrist, bow mount, arrow and release event share the action's time axis. Native loaded/visible events remain explicitly discrete; continuous pose and mount channels are LINEAR dense samples.

Removed the recovery turn beside the helmet by replacing the source27–30 left-arm segment with a connected lowering path. Corrected retrieval clearance with a small eased shoulder-to-wrist swivel that retains the retrieval hand socket. Recomputed planted legs from world targets; canonicalized native TRS before dependent props. See failure_probes.json and first_native_audit_summary.json for the rejected dense pass, not final certification.

The saved_scene_audit.json binds the exact native candidate hash to preserved meshes, materials, UVs/weights, rest bones, mounts and all164 previous actions. audit.json covers399 equipped native integer/half-frame samples at120Hz, actual arm/body/clothing/head/helmet surfaces and containment, bow/string crossings outside12cm grip/nock exclusions, selected actual boot soles, connection error, string/limb lengths and temporal rotations. Workbench candidate_motion.json independently inspects all65 bones, with generic contact checks explicitly NOT_CHECKED; the equipped contact evidence is the separate unit audit. Numeric checks do not establish author approval, continuous swept collision, structural forces/material stiffness, dynamic balance, skin strain or other aiming heights.

Native recreation (headless Blender4.4, `--background --factory-startup -t 2 --python-exit-code 1`):

1. `--python art/sentinel/review/bow_continuity_r23/package.py -- build`
2. `--python art/sentinel/review/bow_continuity_r23/package.py -- fresh`
3. `--python art/sentinel/review/bow_continuity_r23/audit.py -- full`
4. `--python art/sentinel/review/bow_continuity_r23/audit.py -- clips`
5. Workspace Python `art/sentinel/review/bow_continuity_r23/compose.py`.

Open and inspect the complete decoded strips, fixed views and native-motion report before writing visual_review.json. Then run finish.py and `tools/animation.ps1 check --case art/reference_workflow/cases/sentinel-bow-smooth-r23/case.json`. The checker validates evidence consistency only. Keep the human verdict pending until the author reviews this exact candidate. No export, installation or game launch performed.
