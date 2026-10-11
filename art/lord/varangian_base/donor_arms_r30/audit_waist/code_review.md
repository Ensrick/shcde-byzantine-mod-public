# Independent waist builder/audit review

Reviewer: Sol subagent `waist_rig_review`, 2026-10-11. Read-only model review;
root owns model edits, final source authority, export and author review.

## Actual B implementation

Reviewed `donor_arms_r30/waist.py` and `audit.py`, saved `waist_v2/waist.json`
and reopened native Bv2 SHA
`cc4067efa8b5d17d70bfd620a035316c02d0ff2569589b16dc86f2c798e59c4e`.
The native recipe's 500 torso triangles, 0.09341219657533548 m² area, normalized
three-owner mean and four field knots exactly match the independent B proposal.
Surface-area averaging uses raw source triangle geometry, three-vertex owner
means, then normalizes pelvis/spine_01/spine_02. The upper extension uses the
actual unchanged torso height bins. Clamp/smoothstep behavior is correct.

The Bv2 builder's mathematical torso fade is zero at/above 1.12 m. However its
dictionary filtering modifies protected membership metadata there; see reproduced
finding 1. The Bv2 complete original R27 skirt weights are restored exactly.
Raw waist coordinates/faces/UV/materials remain exactly R29. No scene saves or
new model changes were made by this reviewer.

## Reproduced and coverage findings

1. **Protected upper membership regression — reproduced in saved Bv2.**
   `blend(..., t=0)` filters memberships with weight <=1e-9. The independent saved
   field guard finds changed dictionaries among torso vertices >=1.12 m despite
   intended upper protection. Expected B positive-weight values match within
   2.98e-8. All 451 removed memberships were exactly zero; the upper numerical
   error was zero. No visible deformation from these removed memberships is
   asserted. This is an exact-scope/metadata failure, not a claim that the upper
   body visibly moved. Fix by skipping protected vertices before blending. Saved
   audit must compare their dictionaries exactly, not permit whole-torso weights.
   `saved_field_v1` failed log is retained; `saved_field_v2` writes its failure
   receipt before asserting. Never waive protected data just because its current
   deformation contribution is tiny or zero.
2. **Saved field not verified by the main audit — coverage gap.**
   Main signature audit allows arbitrary weight edits anywhere on all waist
   meshes. Source hands/lower panels and internally active belt can pass even
   with the older pelvis-heavy field that flares. Independently reopened native
   v1 fails the frozen B expected-field check. Add declared region/field checks
   derived from immutable source authority and frozen B knots, with a Float32
   tolerance; prove actual failed v1 RED. This verifies the selected recipe,
   not natural garment fit.
3. **Whole-skirt authority must follow the latest visual decision.**
   The Bv2 `check_skirt` permits any upper skin above 0.80 m while guarding shape
   and lower skin. That was a broader old experiment scope. Root has now rejected
   Bv2's assembled appearance and chooses the author's improved **entire R29
   skirt skin unchanged**. Final waist-only allowed weight edits must be the
   three belt/padding/torso meshes, with whole skirt weights exact against
   `baseline_v1/skirt.json` captured from hash-verified R29. Independently original
   raw shape and 1,192 original lower trajectories remain protected. Do not use
   the complete original R27 skin as the final whole-skirt weight authority.
4. **Source guide must be frozen before computation — current path correct,
   recipe invocation gap.**
   Current Bv2 receipt explicitly identifies the correct R29 input. The builder
   itself records its arbitrary input hash but does not assert that it is the
   authoritative R29 before deriving “unchanged original torso” skin. Running
   it on an already reweighted candidate would recompute the guide from a trial.
   Fail closed on the known source SHA before deriving the field. Pin the skirt
   authority snapshot too; a mutable JSON path alone is not immutable authority.
5. **Visibility allowance is stage-specific.**
   Main audit currently permits hiding the original source arms and sleeves,
   although the waist-only builder does not need it. For waist-only acceptance,
   require these bindings unchanged. For the later donor-arm combined stage,
   explicitly allow only those visibility changes after checking replacement
   presence/bindings. Existing original-rig guards protect that rig; they do not
   by themselves establish a new donor mesh's anatomical or visual fit.
6. **Internal activity is a limited diagnostic.**
   Main belt check's temporal edge range >.1 mm establishes some internal motion.
   It does not prove natural bending; more distortion can satisfy it. Our RMS
   values measure evaluated lengths against raw rest lengths, a different
   quantity. Keep the distinction and record actual stable shape/binding/neighbor
   fit. Do not increase stretching just to satisfy an activity threshold or
   silently widen a bound after a failed candidate. Main audit already states
   that activity/contact counts are not visual acceptance.

## Visual rejection supersedes the analytical recommendation

Root inspected all 8 Bv2 front/side phases: padding flare improved, but a visible
horizontal dark split/fold appears across the front skirt at 240. This reviewer
also inspected `waist_review_v3/front_240.png` and sees the dark discontinuity.
The code/field conformance pass is not a visual pass. The archived
`B_FIELD_PROPOSAL.json` full-original-skirt recommendation is superseded for the
final combined model. Retain it as rejected experimental evidence, not a current
authority instruction.

Native v1 also restored complete R27 skin. Therefore the v1-to-Bv2 visual change
cannot be attributed to restoring that skin alone. The B padding/waist fitting
changes its coverage and relationship with the moving skirt, exposing a source
or assembly problem that scalar RMS diagnostics did not catch. This is another
reason to review contiguous surfaces together at complete-motion phases rather
than declaring original donor weights automatically correct.

The next native candidate holds whole R29 skirt skin and applies only coherent B
belt/padding/lower-torso weights, preserving source geometry/body/motion/materials.
Its visible seam, upper padding transition and remaining sleeve/donor-arm fitting
need separate native review. No universal joint, all-action or cape certification
is claimed. Existing code signatures have declared field coverage and do not
audit every possible driver, modifier input or shape-key value.

## Evidence

* Actual native R29 source SHA:
  `d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d`.
* Native v1 comparator SHA:
  `08a62ea7e0556faf000d8fa1d13697985acb49eb8840e9d75efdb46b83ef1cd0`;
  separate `native_v1_inspection` and `native_v1_topology` are read-only.
* Actual v1 RED and Bv2 field/scope review:
  `C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_waist/saved_field_v2/saved_field_review.json`.
  The protected upper-membership failure intentionally prevents a GREEN status.
* Analytical field/shape comparisons: `pad_constant_v1/alternatives.json` and
  earlier saved alternatives. Numerical pass never replaces native visual review.
* Logs remain under `art/varangian/_scratch/logs/lord_r30_readonly_savedfield_v1.*`
  and `lord_r30_readonly_savedfield_v2.*`. A failure is preserved before correction.

## Subsequent code correction reviewed

The current builder/audit were reread after root's waist-v3 changes. The builder
now holds the whole improved R29 skirt, skips torso vertices at/above 1.12 m,
and restricts editable mesh weights to belt, padding and lower torso. The main
audit now compares the whole native R29 skirt snapshot exactly, checks upper
torso dictionaries exactly, and checks the frozen expected B field numerically.
Source-arm visibility exemptions are conditioned on replacement-arm presence.
These address findings 1–3 and the immediate waist-only part of finding 5.

The input-SHA fail-closed recipe gap in finding 4 remains in the version read:
the current v3 receipt identifies correct R29 input, but the builder itself
does not reject a different input before deriving its guide. A readonly final
saved-field guard separately pins the native/source hashes and compares
`baseline_v1/skirt.json` to actual hash-verified R29. Old v2 failure evidence is
retained. The final guard's receipt is `final_saved_field_v1/final_saved_field_review.json`.

The first final-guard run intentionally retained its own coverage mistake as
evidence: it required identical vertex-group names even on the edited rigid
belt/padding. Those surfaces need the declared pelvis/spine_02 additions for B.
The corrected guard retains all source groups in original order and allows only
missing central owners to be appended. No model changed between these tests.
The corrected receipt is `final_saved_field_v2/final_saved_field_review.json`;
the earlier RED receipt is not represented as a model deformation failure.

Corrected independent reopened v3 guard completed **PASS** for native SHA
`29ccea60895e45095ad418e9ba1d6aa143d3d7516cebbb1b84f673d4946fb2c5`.
The frozen whole-R29 snapshot equals actual hash-verified native R29; the entire
v3 skirt equals that snapshot. All 1,192 original lower vertices' source weights
and raw original coordinates remain exact. The B field maximum weight error is
2.98e-8, all 919 torso vertices at/above 1.12 m retain exact dictionaries, raw
coordinates/topology/UV/materials are exact, and belt/padding append only the
declared pelvis/spine_02 groups. Actual v1 fails the B field, and actual v2 fails
the final whole-skirt and upper-metadata scope. This independent guard does not
replace root's motion/rig tests or native assembled visual review.

## Combined donor-arm / waist native addendum

The same independent saved-field check was run headlessly on the combined
native, without any fitting, native save, game launch or desktop control:

* Candidate: `combined_v1/Lord_R30_Shared_Waist.blend`.
* Native SHA: `160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08`.
* Declared precursor donor-arm native SHA:
  `b67f5c0642929617d6c22127dcc06644a2c2f19ee7393151f96e42752b083e1f`.
* Independent result: **PASS**. Whole improved R29 skirt equals the
  hash-verified native snapshot exactly; all 1,192 original lower vertices'
  raw coordinates and source skin remain protected. Protected upper torso
  dictionaries are exact; all three waist surfaces match the frozen B field
  within 2.98e-8. Coordinates, polygon topology, UV and material slots are
  unchanged. Existing vertex-group order is preserved; only declared central
  owners are added to belt/padding.
* Full external receipt:
  `C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_waist/combined_final_v1/final_saved_field_review.json`.
  A repository copy is [combined_final_v1.json](combined_final_v1.json).

The guard now accepts only explicitly hash-pinned v3/combined review targets and
their declared precursor hashes; it still derives expectations from frozen R29,
not the candidate's own receipt. Actual v1 and v2 remain RED comparators. The
combined precursor's different hash is intentional donor-arm work, not permission
to derive future waist authority from arbitrary trial input. Root's separate
main audit and three-angle full-motion review cover combined rig/motion and
visible arm/garment fit. This saved field/raw scope PASS alone does not certify
those, cape physics, or all actions.
