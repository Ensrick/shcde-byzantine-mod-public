# R12 Trial Review

Private-only new action, no installation or live test. R11 source remains intact.
Engineering/failed-change procedures reread2026-10-09. Single-agent self-audit.

## Body A, Retained Build Failure

The first build completed its native key-generation loop but stopped before
saving: `AssertionError: Original asset identity changed`. It compared the entire
datablock bank with exact equality after importing a disposable Quaternius donor.
Deleting the donor objects does not also delete its material datablocks.

Correction for B: check every sealed original identity by name/hash, retaining
the source registry separately from extra imported reference datablocks. Never
drop an original mismatch. The new diagnostics list original differences and
added identities before refusing any source change. This is a tooling failure,
not evidence of a natural or clear equipped motion. No A candidate was promoted.

## Observed Source Motion Contact

Read-only elbow-lift audition: original hinge/wrist limits pass at30..95 degrees
of additional elbow flex. The frozen cloak is crossed by the pommel at early
phases (e.g.1128 pairs at30-degree lift), although it clears at70..95 degrees.
Fresh native cloth is therefore required for clothed playback. Do not treat
the frozen static drape or the joint-range pass as a complete-animation pass.

## Body B, Bounded Performance Stop

B's actual preservation report has no original mismatches and only the two
imported reference materials M_Joints.001/M_Main.001. It was stopped before
saving after inspection exposed an inefficient verification generator: it
recomputed the entire original-action fingerprint bank once per action. Compute
that bank once, then compare its entries. The owned body_b process was identified
by its exact command before stopping; unrelated Blender jobs were untouched.
Keep body_b/preservation_pre_save.json as actual evidence, not a completed clip.

## Cloth A, Rejected Drape

Frozen scene855824fe9486473f3e646512a0cd07002a3a3c091a8dd0c9a37ae41c447e4a51,
raw cache native_cloth.npz and complete log retained under cloth_a. Actual native
loop drift: mantle0.3720, cloak1.5332 scene units. Rear final and right lifted
production images in cloth_proof_a were opened: cloak is pulled up and around
the flank. This is not the approved R11 hanging silhouette or a ready idle loop.
The first crop also exposes the raised sword at the right-frame boundary.

The old copied presets have goal_friction0 and no free-drape rest support.
That is an observed setting, not proof that it alone caused the wrap. Consulted
the actual guided native-cloth/damping findings in AI_ANIMATION_WORKFLOW.md;
Engineering/failed-change rules reread before B. B tests local graded rest
support and goal damping40, with lighter noise-free headwind, retaining source
garments and original body/action/grasp. This is not a universal cloth preset.
No output projection, temporal filtering or scene-data overwrite is permitted.

Cached render probe: exact actual frame181 compared with uncached OptiX32;
neutral mean differences0.00151/0.00155 and maxima2 bytes; masks identical.
This does not certify the full cache. Per-context engine reset and projected
actual-helmet interior checks must accompany any complete cached review.

## Cloth B, Attachment Validation Failure

The guided trial stopped before native baking at the nonempty hard-pin check.
Log cloth_b.log is retained; no B output was saved. Read-only mesh inspection
reproduces zero vertices within the guessed0.25 neck radius, and the cloak's
upper seam is below the guessed3.65 height. The cloak is attached under the
mantle, not directly to the neck. Failure rules reread before correction.

Cloth C derives its hard-attachment band from each approved garment's actual
existing pin group and uppermost seam vertex (top0.20 scene units). Soft rest
support is still native simulation input, not a post-bake corrective morph.
The populated pin count is checked before any bake. This fixes the attachment
selection error, not yet evidence of successful cloth motion or author approval.

## Saved Audit A, Hidden-Alternative Evaluation Failure

Saved candidate C c495dbfc8079138db8a3ed270c03d3f382b876040fed8d634219fa8bd14ebdb4
passed original identity/curve/limit comparison and481 native joint phases.
Mount maximum0.01656 failed. Actual per-object inspection shows this occurs only
on hidden Heater2/kites, not the displayed Heater1 or sword (maximum0.00000191).
Blender excludes those hidden alternatives from ordinary dependency evaluation;
their readback world matrix is stale as the spine breath moves the hand.

Reproduce with check_grasp_evaluation.py: baseline hidden RED above0.01, visible
mounts GREEN; enabling alternative viewport evaluation while preserving render
visibility gives GREEN below0.00000191 over five actual/fractional phases.
Correct the saved audit to evaluate its targets, not relax mount tolerance or
change body/grasp/baked garments. Full native/visual rerun remains mandatory.
Engineering/failed-change procedures reread before this correction. No installed
bytes or source scene were changed. Audit A log is preserved as audit_c.log.

## Saved Audit B, Absolute-Key Clock Rounding

Full saved geometry/joint/preservation checks finish, then the first frozen
comparison stops: expected2e-6 exceeded. Actual stored Native keys exactly match
NPZ (zero coordinate error). Blender's autogenerated absolute key times are not
exact multiples of10: Native301.frame is3010.0078125 while eval_time is3010.
This produces tiny adjacent-sample interpolation, up to0.00007868 local units,
not a new cloth simulation or corrupted frozen coordinates. Diagnostic measured
the exact key coordinates, active clock and evaluated geometry in the real file.

Corrected verification retains exact raw-key equality and separately bounds
evaluated error by the measured time mismatch/neighbor gap times the actual
adjacent coordinate delta plus2e-6 floating arithmetic allowance. It does not
raise a joint/grasp limit or change cloth output. Full audit rerun required.
Prior audit_c_evaluated.log retained. Procedures reread before correction.

## Saved Gaze Versus Construction Diagnostic

check_return's first strict1-degree check stopped. The construction receipt's
0.063-degree value uses the eye position before turning the neck/head; that is
not the saved turned eye. Actual frame181 eye shifts0.027/0.070/0.008 scene units.
The authored helmet-forward still points toward the blade, but not with the
construction receipt's exact-error claim. Keep that receipt historical; measure
actual saved fractional gaze and report it separately. Inspection criterion is
approximate helmet-forward within5 degrees, not clinical eye tracking. No model,
pose, anatomy range or baked cloth changes are made to pass this diagnostic.
