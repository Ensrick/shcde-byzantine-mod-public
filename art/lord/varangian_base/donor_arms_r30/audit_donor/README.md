# R30 isolated donor-arm prototype

This replaces visible oversized Quaternius cap/sleeve covering with **actual
Fantasy scaled armor by nordwar**, retaining the Lord's protected original closed
hands, source arm rig/controls/poses, rigid Viking lamellar bracers, and mace.
It does not replace the Chinese armor chest/waist/skirt, retarget animation,
rebuild cape cloth, export sprites, or install anything in the game.

Read `DONOR_INVESTIGATION.md` for native source identities, exact source hashes,
CC BY attribution and verified original full-arm component boundaries. In
particular, Torso11/12 are only the upper scales; Torso7/8 supply continuous elbow
and forearm covering. None of these donor downloads has an original armature.

## Recipes and evidence

- `inventory.py` inventories original native donor files and imported DAE.
- `source_proof.py` renders the actual original donor geometry with component
  colors; this distinguishes native coverage from invented anatomical claims.
- `build_arm.py` starts exact immutable R29. It fits real donor surfaces to the
  **existing source rest joints**, skins them only to the corresponding named
  upper/lower arm, and clones closed-hand faces with source vertex IDs. It never
  moves a source joint to clear armor. Original donor UV and PBR maps are retained.
- `preview_arm_fit.py` produces explicitly unaccepted five-angle fit views.
- `fit_shoulder_v2.py` adds only a small proximal shoulder support where v1 shows
  a seam. Source vertex coordinates/UV/weights are kept exact, the separate giant
  cap remains hidden, and a new rough leather material belongs to that new clone.
- `inset_shoulder_v3.py` fits only this newly added support beneath the actual
  donor plate, using a declared 0.70→0.84 radial taper about the original rest
  upper-arm axis. Source IDs/topology/UV/weights remain exact; fitted new-clone
  coordinates are guarded against the explicit transform. Hidden source arms
  remain entirely untouched. V2's visible puff is a rejected fit, not final art.
- `review_arm.py` freshly pairs exact original and candidate, checks all original
  raw mesh and shape-key content plus every key value, verifies source-ID hand
  and shoulder subsets, and runs original arm/clavicle guards on all 121 native
  carry-walk frames. It also checks finite constant evaluated surface counts and
  records sampled contacts. Five native views render only after exact gates pass.
- `diagnose_saved.py` and `diagnose_startup.py` preserve read-state diagnosis.
  `FAILED_CHANGE_REVIEW.md` records rejected trials without inventing causes.

External artifacts are in
`C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_donor/`.
Selected result is `arm_v3/Lord_R30_Donor_Arms_Prototype.blend`, SHA256
`b67f5c0642929617d6c22127dcc06644a2c2f19ee7393151f96e42752b083e1f`.
Its independent saved `arm_review_v3/audit.json` passes all 121 native carry
frames; all five audited native views were inspected. Root accepted the local
fit for combined walking review. See `HANDOFF_ARM_V3.md` for exact integration
scope and the held rear torso-strip caveat. V1/V2 remain failed visual trials.
Run scripts through the existing hidden headless two-thread
`art/lord/animation_review/run_review.ps1`, with a new output directory and log tag
for each trial. Do not overwrite failed native files or authority receipts.

## Integration gate and limitations

The parent owns shared waist work and combined-model integration. A saved build
with a passing source guard is a candidate, not proof of appearance or complete
anatomy. Root must inspect front, both quarter/side coverage and rear shoulder
seams, review the full moving carry loop, and check the combined waist/arm model
again before committing. Full-action validation and cloth baking are separate.
The sampled BVH contacts are diagnostics, not accepted collision-clearance tests.
There is no native file overwrite, game deployment, or public raw donor upload.
Inherited authoring envelopes and exact neutral-wrist/clavicle/finger guards
protect this reviewed carrying case; they are not proved universal human joint
limits or certification of other actions. The owned claim is released; root may
commit this entire owned `audit_donor` recipe/docs folder in its isolated index.
