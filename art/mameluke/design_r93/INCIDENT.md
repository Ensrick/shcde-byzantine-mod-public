# R92 rejected: missing rear skull and stretched forward neck

Author, 2026-10-11: “It's very bad, and looks completely broken”;
“avoid this open gap in the back of his head (maybe do to no hair?”;
“why his head is jutting forward and his neck looks stretched out”;
“Somehow, this is still an improvement”; “we can't afford to have you miss
things like this, so find a way to understand what's wrong.”

R92 is REJECTED. Freeze private commit `9b514ce2`, native SHA
`a056282e50be3ad9a3615f9910bc72efe950c84ee612de72bab2d6728b99f3a0`,
and verified Downloads archive SHA
`c3d74901e99592440716688d0bf7d32eb4e8708c08caef834126406b84de66d8`.
Historical receipts remain unchanged. No installation/game log exists for this
static candidate; no game was launched or modified.

## Acceptance contract

| Requirement | Forbidden substitute / necessary proof |
|---|---|
| Complete actual rear skull and neck | Hair/mail that merely hides missing skin is insufficient; original unmasked CC0 topology and candidate true back/side proof |
| Head sits naturally on the body | No detached-head object translation or elongated neck bridge; original geometry and native neck/head pose must be examined together |
| Plausible neck length and head alignment | Original human source comparison, semantic joint/surface anchors, and matched true-side silhouettes; a donor-body hash is not anatomy acceptance |
| Preserve improvements and design | Original source scale suit, body skinning, torso/arm pose except justified coupled head/neck adjustments, fists/grips, horse, ten finishes and equipment |
| More reliable review | Explicit defect-specific PASS/FAIL/NOT CHECKED; independent reviewer must inspect full saved candidate and uncovered skin views |
| No interference / premature export | Private headless Blender only, no desktop/Steam/game/sprites/runtime/install |

Separate diagnostic owners examine stale head masks, actual neck/head pose and
missed visual acceptance. Root owns assembly/candidate and tracking. Diagnostics
derive from frozen sources without modifying the historical scenes. Record
observations, hypotheses and actual correction scope separately. Preserve failed
trials rather than stacking speculative edits. Author verdict remains pending.

Initial reproduced findings: R26's `Hide_scalp_covered_by_helmet_R26` masks 158
vertices selected for an older helmet assembly; the equipped model still has a
cut in the occiput. R92's lower-neck extension closes one opening while lengthening
an already inclined silhouette. Independent review identifies both defects in
the very images marked inspected; opening an image was mistaken for evaluating
each anatomical condition. No additional correction is accepted yet.

Root trial v1 stopped before corrected images/save: a 0.1-micrometre posed
endpoint length check failed on a 0.119-micrometre contraction. The independently
recorded coordinate float32 ULP at the 2m head elevation is 0.238 micrometres.
`pose_length_failure_v1.json` preserves the actual before/after values; failed
recipe/logs remain. Replacement pose code retains native pose scale components
and armature rest lengths EXACTLY, then separately measures endpoint-derived
length within two actual coordinate ULPs. This corrects a precision-invalid
assertion; it neither authorizes neck scaling nor excuses anatomical distortion.

## Recovery trial v2: independently rejected at the collar

The verified source recovery restores all original skull skin and adds 81 actual
CC0 neck vertices/140 faces, selected by central anatomy, original seam
connectivity and exclusion of arm weights. All 1603 old source coordinates,
2896 old polygons, UVs, skin weights, colors and packed original normals remain
exact. Protected strong-Head face normal directions remain exact. The old Mask
is disabled in the actual production modifier state, not just a diagnostic.

All five root native views were opened. Independent
`review_audit/trial_neck_v2_independent_review.json` records: rear skull
continuity PASS, upright/less-stretched silhouette PASS, complete neck/collar
assembly FAIL. The front lower skin terminates in a projecting bib/tongue and a
side black slit. Moving the native neck down another 5mm does not solve the shape.
Do not present it as fixed or hide it with helmet-mail/beard. The current actual
collar opening must be identified before fitting the lower skin boundary into it.

Whole-helmet checks also separate opaque shell/nasal/wrap from mail. The
proportional 1.075 complete-kit transform with 9mm rearward seating clears
opaque shell, original nasal guard, wrap and eyes, while retaining all folds
and UVs. It leaves 740 skin crossings on 52 lower mail rings, up to 8.6mm local
penetration, entirely below the Head origin. Those are OPEN, not a fully clear
helmet. Fit the anatomical lower neck first, then re-evaluate actual mail.

Preserved failed experiments: source-height-only append included T-pose arm
strips; the bounded original-topology neck selection excludes them. Re-encoding
all custom normals changed protected face normals; leaving the original packed
`custom_normal` data intact prevents that regression. Old radial wrap reseating
missed 102 seam rays and was rejected before mutation; a coherent uniform
helmet-and-wrap transform replaces it without skipped points. Original native
scenes and all failed recipes/logs remain preserved.

## Bounded source-neck fit and actual normal correction

The actual armor opening is a closed 14-node lip, 115 × 86 mm. The recovered
source cut has 34 logical nodes/38 raw seam copies and spans 286 × 183 mm; it
includes the source model's upper-chest flare. The frozen collar helper fits
only the independently labeled lower-neck surface, keeping 1308 original
head coordinates outside its 295-original-vertex selection exact. Its largest
world displacement is 123.2 mm at that flare, not the face or skull. Original
armor mesh coordinates remain unchanged; its real neck-weighted collar follows
the native pose adjustment. All cut points sit 4 mm inward/7 mm under the lip;
306 samples cover every edge and all eight sectors. Static triangle comparison
finds no new numerical degeneracies, normal-dot negatives or strict nonadjacent
crossing in the 666 affected triangles. This does not prove motion clearance.

Complete fitted-head kit checking now finds zero helmet/head/eye crossings
across all 1401 components, and zero nasal/wrap head/eye crossings, without
changing any lower-mail ring beyond the proportional whole-kit fit.

The first normal patch preserved encoded entries but left a visible nape band.
An initial albedo probe accidentally modified a DATA slot while the actual
mesh used an OBJECT-linked material; its texture diagnosis was retracted.
Correct actual-material tests isolate a posterior upper-neck normal-fan
discontinuity. The frozen second patch smooths/tapers only that anatomical fan:
2716 corrected corners, 6392 other face/scalp corners with exactly unchanged
absolute bind/native decoded vectors. Two uncovered native proofs were opened
by root and independent reviewer: the hard band is gone. No shader/image change.

First saved dressed previews cropped the tall helmet peak despite the larger
guessed camera. They are historical FAILED framing evidence. Replacement
framing derives from every actual face-bearing evaluated head/kit point and
checks projected padding. Its first guard also rejected a stale camera-world
matrix before rendering; explicitly updating the dependency graph corrects
that measurement. These camera failures changed no native model and remain
preserved. Only the replacement fully framed dressed images are eligible for
final review.
