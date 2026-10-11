# Independent R92 rejection audit

Reviewer: Codex independent subagent, 2026-10-11. Scope: read-only inspection
of R92 model evidence and process. No model, game, desktop or shared-guide edits.

Failed native scene SHA-256:
`a056282e50be3ad9a3615f9910bc72efe950c84ee612de72bab2d6728b99f3a0`.
The author's latest report is authoritative: completely broken appearance,
rear-head gap, head jutting forward, stretched neck. R92 is rejected, not pending.

## What the actual images show

Opened `assembly_four_angles.jpg`, `neck_before_after.jpg` and
`full_mounted.jpg` through the image-view tool. The isolated before/after is the
strongest evidence: both heads have a large cut-like dark discontinuity behind
the ear extending up through the rear scalp. The candidate closes the low neck/collar separation,
but retains the rear-head defect and a long, forward-inclined exposed neck.
The helmet/mail obscure part of that defect in the dressed sheet; the overall
side silhouette still looks stretched and head-forward. Absence of hair does
not by itself remove the underlying skull. A Mask/cut defect is a hypothesis
requiring masked/unmasked native comparison, not yet a reproduced code cause.
Also opened the actual diagnostic front/back PNGs and the dressed quarter JPG.
The rear has a stark dark scalp cap and broad trapezoidal neck. Rendered darkness
alone cannot distinguish missing polygons, reversed/back-facing surfaces and an
inherited black hair/material region: test material slots and normals as well as
Mask-generated boundaries before creating replacement geometry.

The preserved Cataphract carrier/armor is useful donor evidence. Its replaced
helmet-head interface is not a human head/neck-fit reference. The original
Mameluke masked head is also a preservation checkpoint, not a valid anatomy
benchmark. Keeping those surfaces unchanged can preserve the very defect being
reported. Do not solve this by adding hair, raising shoulders, or stretching the
neck again before identifying complete original head/neck geometry.

Code-level hypothesis to reproduce: R92 fixes the face/skull while lowering the
lower-neck band by up to 60 mm, shifting it rearward by 22 mm and narrowing it by
12%. This can lengthen the apparent neck and accentuate the fixed head's forward
offset without changing any Head-bone matrix. The receipt's exact neck/head
carrier matrices therefore do not rule out the author's posture complaint.

## Why the review did not reject it

| Defect in the gate | Evidence | Immediate correction |
|---|---|---|
| Review answered only the lower collar gap | `review_receipt.json` claims neck continuity; the isolated image visibly retains the rear cut | Separate scalp completeness, neck proportion and head placement verdicts |
| Preservation was substituted for assembly validity | Face/scalp hash unchanged and donor torso within 2 micrometers | Keep preservation checks, add independent assembled-surface checks |
| A concealed donor interface was treated as sufficient | Cataphract helmet hides its head | Use complete human-authored CC0 head/body as anatomical reference |
| Significant proportion edit had no silhouette gate | `assembly.py` moves lower neck up to 60 mm in bind space | Compare complete source and candidate neck/skull landmarks under the same pose and view |
| Opening images was recorded as a passing activity | `all_final_frames_and_compositions_opened: true`; no scalp-hole or posture verdict | For each complaint record PASS / FAIL / NOT CHECKED with specific image and reason |
| Labels pre-empted the visual finding | Composite labels call the candidate neck “continuous” | Label versions/scope neutrally until the condition is independently verified |

## Executable preflight to add now

These are proposed acceptance checks, not checks implemented by this audit.

1. **Evaluate actual rendered surfaces.** Persist original vertex IDs, evaluate
   the native modifier stack, and use polygon-referenced vertices only. Record
   visible/render modifier flags, Mask group/invert/threshold, Armature target,
   parent/world transforms and the actual pose frame. Compare the current head
   with the same source in memory with its Mask disabled; never save that probe.
   Missing correspondence or an empty semantic region is NOT CHECKED and stops
   promotion.
2. **Detect introduced cuts.** Count polygon incidence for each undirected edge
   on the complete source and evaluated masked head. With stable original IDs,
   report edges that were internal in the complete head but are boundaries after
   masking. Group them into connected components and render their labels.
   Any introduced boundary in the identified rear scalp/occiput or upper-neck
   region is a failure unless it is explicitly approved and fully covered by a
   genuine adjoining surface in every relevant view. Do not require every head
   edge globally to be manifold: intentional mouth/eye/neck cuts need a separate
   inventory rather than an indiscriminate zero-boundary assertion.
3. **Measure real head placement.** Identify labeled face-bearing skull, rear
   neck, lower-neck and upper-torso/collar regions on the complete human source.
   In the actor's forward/up frame, record skull center relative to shoulder/collar
   center, neck axis inclination, and neck-surface edge-length changes. Compare
   rest, reference pose and candidate in the SAME pose frame. Report signed
   forward offset and local stretch distribution, not just a bone matrix or
   global bounding box. A threshold must come from the chosen reference and
   intended posture; do not invent a universal medical limit. A substantial
   change is a reason to stop for shape review, even when all vertices are finite.
4. **Check the entire collar interface.** Sample the actual lower-neck boundary
   around front, back and both sides against the collar surface; record the
   worst separation and whether the skin base is contained/covered by the
   intended collar volume. One closest vertex pair is insufficient. A gap may be
   hidden on the near side and open on the far side. Do not conflate a torso
   exact-copy assertion with collar contact.
5. **Prove the rejected baseline fails.** Run scalp-cut/posture checks on R92
   first. If they do not flag the obvious rejected images, they are diagnostic
   data, not acceptance gates. Re-run the same checks on the candidate without
   changing the source/threshold to manufacture a pass.

## Proof images required before sharing a corrected candidate

- Fixed-camera, equal-scale COMPLETE HUMAN SOURCE / R92 / CANDIDATE true-side
  comparison, including the full skull, neck and shoulders. No automatic
  recentering of each head, which would hide a placement error.
- Candidate rear and both sides without helmet, helmet-mail, beard or hair.
  Keep the real head Mask state for the production proof; add a separate labeled
  Mask-off diagnostic. A plain contrasting background makes missing surface
  easier to see. At least one posterior quarter view must show behind the ear.
- Corresponding dressed native Cycles front/side/back/quarter views, with the
  complete head and collar visible at useful size; then a full mounted view.
  Matching lights/cameras and an uncropped relevant surface matter more than
  a large whole-horse image. Any deliberate hide is disclosed as diagnostic.
- For each image the independent reviewer writes what was inspected and a
  verdict on rear-head continuity, normal-looking neck length, head/torso
  relationship, helmet seat and original armor preservation. If uncertain, say
  uncertain and keep it out of a “fixed” announcement.

Static acceptance does not certify the untouched animation bank, future body
deformation, all materials/team colors or game integration. Those remain open.

## Primary documentation checked

The Blender manual documents that Mask can remove vertices based on a chosen
group, with inversion/threshold and optional smoothed contour cutting. A group
name alone cannot establish complete anatomy. See [Mask modifier](https://docs.blender.org/manual/en/4.4/modeling/modifiers/generate/mask.html).
The Armature target and deformation settings determine the visible skinned
result; preserving raw mesh coordinates is a separate condition. See
[Armature modifier](https://docs.blender.org/manual/en/4.4/modeling/modifiers/deform/armature.html).
The manual also distinguishes rest from pose position, so bind equivalence is
not a complete pose-fit verdict. See [Armature pose state](https://docs.blender.org/manual/en/4.4/animation/armatures/properties/introduction.html).

Research limitation: direct page opens returned 402, but indexed primary
Blender manual results supplied these documented option/state descriptions.
No medical range, universal neutral-posture standard or finished automatic
anatomy detector is claimed here.

## Follow-up: independent inspection of the head-audit experiment

Opened all six actual native PNGs from `design_r93/head_audit` after the separate
head auditor's run. Its Mask-only switch-off experiment restores the real skull
surface: `naked_masked.png` / `naked_restored_scalp.png` visibly reproduce the
rear opening and restore the rounded back of the head. The peer receipt counts
158 restored face-bearing vertices and 344 polygons. Thus the rear-hole cause
is now reproduced as the active R26 scalp Mask, rather than missing hair.
I independently inspected the images but did not rerun that Blender experiment.

The dressed restored views also clearly show skin protruding through the back
and side helmet rim. They FAIL finished fitting. The restored naked rear still
has the elongated/flared lower neck. Restoring the scalp is a necessary diagnosis
and correction step, not acceptance of the head/neck/helmet assembly. These
actual baseline-failure images should be retained as the regression fixtures.

See [head auditor's source/count details](../head_audit/README.md).

## Follow-up: authored-neck and fitted-collar trials

The first complete-source trial is independently rejected for its skin bib and
side tongue: [trial review](TRIAL_NECK_V2_REVIEW.md). The subsequent actual
collar-boundary fit removes those visible defects in the four inspected naked
views. Its [independent review receipt](collar_trial_v1_independent_review.json)
records measured boundary containment but keeps a visible nape shading band,
decoded-normal preservation, saved dressed helmet fitting and motion review
open. Neither trial has final author acceptance.

The initial baseline restoration predicate in `baseline_preflight.json` applies
to restoring source geometry before fitting. The approved local fitting scope
can subsequently change verified lower-neck vertices; it must protect all
nonselected face/scalp vertices and original topology/UVs/weights, rather than
pretending every original head coordinate remains fixed after the necessary
collar fit. The fit selection/proof and exact changed IDs are recorded by root.
Packed custom-normal bytes remaining equal do not prove the actual decoded
corner normals remain equal after adjacent geometry changes; the fitted trial
reports a 0.177758 maximum component change even on strongly Head-weighted
corners. This must be interpreted and visually checked, not called preservation.

## Final saved-native static review

Independently opened all 12 canonical PNGs and verified their hashes against the
completed render receipt and native SHA
`94e14d5589463463f427ffc479a857f0af5eed7c4df392af331c1b29f864d3c1`.
The five uncovered views, five dressed views and two mounted views clear the
reported rear skull hole, head jut, stretched neck, nape shading band and skin
bib/tongue defects for this static sample. See
[the final scoped verdict](SAVED_NATIVE_REVIEW.json).

The first saved dressed proofs still cropped the helmet spike. Independent review
caught this even after the camera was enlarged. They were superseded with v3
proofs whose camera framing uses actual evaluated head/helmet surface points
and explicit image padding. Thus image opening, geometric coverage and an
explicit defect verdict remain separate requirements; a successful render
operation is not proof that the relevant object is fully visible.

Author approval, motion deformation, palette-wide appearance and game review
remain pending. This is not approval of the complete unit.
