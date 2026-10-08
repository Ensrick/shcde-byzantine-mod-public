# Mounting Cloak Repair R33

State: OPEN. Author requests a working version on 2026-10-08 after the R32
diagnostic GIF. No corrected action has been approved or installed.

The author observes the cloak catching on the raised foot, saddle, sword and
sheath. The author also questioned whether the long wait was a pending bake.
R32's GIF was newly rendered from an already completed failed cloth bake, not
a corrected simulation. This was poorly communicated; do not repeat it.

Failed baseline F frozen scene SHA256:
`542c3d6013c2379154b9580740211d9eb171da2a924e4a3f66f3f611ec4010db`.
Native samples: `a5af85f9ad37b9b9035d374f9455191544aee3bbaf783bbb1c7f4db46c0b8e1b`.
Its bake receipt reports 246.62 seconds; the GIF production render took about
180 seconds. No live simulation was performed by that GIF renderer. These
timings do not establish what caused the cloth instability.

## Contract

| Requirement | Check |
| --- | --- |
| Normal standing drape at entry | Matched standing reference and actual equipped clearance |
| Stable cloak through climb, leg crossing, seat and pickup | Fresh native cache; shape/stretch/contact checks and complete four-view motion |
| Mantle remains secured, no shoulder bunching | Actual moving collar/mantle relationship and visual review |
| Preserve rider, horse, sword/scabbard, shield and materials | Fresh source/candidate preservation audit |
| Frozen deterministic playback | Saved scene against native samples; no active physics on render input |
| No concealed failed physics | No disabled-contact final candidate, post-bake contact projection or old GIF substitution |

## Evidence and Status

Existing F coarse probe reports self-intersections from frame4, before the leg
crossing, and severe early edge stretch. Peak is 4534 coarse self pairs and
17.30 times rest edge length. This is a failed simulation, not a settling delay.
Exact cause and individually responsible contacts remain under investigation.
Scoped R28 resting shield/R26 sword approvals are protected, not whole-action
approval. No game/export/install or accepted preview pointer will be changed.

Self-review only. Workbench discovery found no Hospitaller route or mounting
donor in installed animation sources; retain the current mounting body action.

R33 isolation A reproduces the first12 F frames with exactly zero replay error.
No-object isolation stays at the initial1.20 rest-edge ratio without self pairs;
no-wind still fails. Body-only reaches9.10 rest-edge ratio and381 coarse self
pairs; weapon-only and mantle-only do not reproduce the rapid collapse.
These isolate an early body-contact failure, not every later gear interaction.

Disposable prefit B and closed-body B test construction exposed a new harness
defect: its cloth modifier was live while fitting/tracking geometry, before
the explicit bake. Stopped only owned closed-body B process. Those fit results
are not a valid correction or clean isolation. Preparation now disables the
modifier until all collision/anchor tracks and cache bounds are finalized.
The baseline/no-object/individual-contact tests did not perform those track
construction loops and the recorded exact baseline replay remains valid.

## Rejected Hypotheses

Closed per-bone hulls and normal/single-sided response changes do not cure the
failure. The hulls are closed individually, not a verified union or coverage
certificate for the moving clothed body. Do not present them as validated
anatomical collision shapes. Nearest-normal point fitting distorts the grid
without resolving its triangle contacts. A low vertex mass alone also fails.

R33 shoulder-fit changes made the initial mantle contact worse: the exact
coarse triangle check reports621 crossings over rows0..7. That candidate and
its complete144-frame bake are rejected. Never promote the improved first24
frames while ignoring later collapse. An independently rescaled mass/bending/
wind trial also failed; these parameters are not physically calibrated.

The claimed Basis-rest-key bug was an incorrect source-code inference. An
explicit non-Basis rest key exactly reproduces the baseline. It is not a fix,
and the author was corrected. Read the RNA mapping as well as the solver before
asserting an API index bug; do not use a changed diagnostic denominator as proof
that the simulation changed. The duplicated-rest trial is retained as a
negative control.

## Current Bounded Correction

Join the cape's41-point upper seam to the actual secured mantle's rear hem:
native row12 columns7..21, arc-length resampled to41 points. This avoids placing
the free fabric between intersecting mantle/body layers. Track that real hem
at287 half-frame phases instead of attaching the broad cape edge rigidly to
Spine2 inside the upper arms. Preserve mantle geometry/motion and all rider,
horse/equipment/material data. Fit the initial free garment before baking;
no output contact projection is allowed.

The24-frame native test has no coarse BVH self pairs and keeps a hanging hem,
with all35 actual equipped contacts and self collision enabled. Only48 points
need additional radial clearance (maximum48.35mm). This is early regression
evidence, not complete mounting approval. The full action, exact displayed
contacts, reopened playback and production four-view images remain required.

## Complete C Review, 2026-10-08

The first full mantle-joined A bake avoids sustained collapse, but has a5.199
maximum stored-rest edge ratio. Constant material correspondence with an82-point
hard strip (B) worsens stretch to6.031 and sampled body contacts. Both retained,
not selected. C keeps constant material correspondence but the original narrow
41-point hard seam and next-row soft pins. Complete144-frame native bake uses
all35 actual equipped contacts, self collision and original constant headwind.
Maximum stored-rest edge ratio2.740; no early24 or final self pairs. This is not
a calibrated textile or a zero-contact pass.

Strict native self-crossing refinement confirms30 affected frames, maximum14
pairs: sewn-adjacent rows0..3 during61..75, lower hem at83/84, and small free-sheet
folds later. The13-phase dense displayed check retains entry sheathed-carrier
crossings82, body crossings12 at61, and unclassified mantle/sewn-layer contacts.
No post-bake projection or disabled-contact native candidate was used.

Self-audit preserves316 original meshes,109 actions, three rigs,209 materials,
47 images and all287 half-frame body/equipment poses. All144 reopened display
samples match frozen native display within1.1 micrometers. Renderer has no live
cloth/collision. Complete Cycles neutral/mask render432PNGs covers54 phases/four
views; every encoded GIF frame opened on12 decoded pages. The old entry collapse
and retraction are absent in this review; normal hanging start and moving cloth
through climb/seating/pickup are visible. Brief folds/stretch and contact findings
remain, so C is PROPOSED for author review, not collision-free or approved.

Both fresh R33 GIFs are hash-verified in Downloads, no old failed GIF substitution.
No accepted pointer, dismount, game/export/install progression. The evidence
packager initially assumed collider_count existed in all old isolation receipts;
it stopped on a missing field after writing partial reports. Preserve that partial
output locally; represent unavailable historical counts as null, not zero. Current
C retains the strict35-contact prerequisite. Historical receipts stay unchanged.

Final ad-hoc package readback initially checked a nonexistent renderer `files`
field instead of its actual `images` array. It stopped on coverage mismatch;
the renderer receipt and432 image files were intact. Corrected schema readback
passes candidate hash/144 native phases/432 renders/12 opened pages/protected
motion/native RGB/Downloads GIF hashes. Source checkpoint515bd553 is PROPOSED,
not an acceptance verdict. Do not continue a grouped command sequence past a
failed gate; inspect its actual schema before recording a pass.
