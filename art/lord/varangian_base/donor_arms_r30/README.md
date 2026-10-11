# Lord R30: donor arms and coherent waist

The author reports that R29 is massively improved, with remaining rigid belt,
walking padding flare and oversized Quaternius sleeves. This round preserves
that improved body, entire R29 skirt and carry action. It fits actual Fantasy
Scaled armor shoulders, upper arms and continuous elbow/forearm sleeves, keeping
the original closed Quaternius fists and lamellar bracers.

Current proposed native, its exact hash and completed review media are selected
by `PROPOSED_REVIEW.json`. Author review is pending. No cape solve, new action,
sprite export or game installation is part of this fitting round.

Review media: `C:/Users/danjo/Downloads/Lord_Waist_Arms_R30/` contains the complete
quarter, side and rear walk loops, front/arm/waist stills and all-frame sheets.
The saved combined scene passes the independent waist field review, 241
half-frame source guards and 121-frame lower-panel/palm/mace comparisons (zero
motion error). Root inspected all 180 rendered frames. The narrow held rear
shoulder torso strip and original rear skirt panel shapes remain visible;
`VISUAL_REVIEW.json` records the actual observations and limits.

## Part authority and fitting

R29 native authority: `C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend`,
SHA256 `d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d`, commit
`efd8845007`. Its original lower-skirt authority remains the independently frozen
R27 source in R29. `baseline.py` freezes appearance, original source-arm controls,
1,192 lower-panel trajectories, two palm matrices and the mace at121 phases.

* Waist: original torso surface triangles within the actual belt bounds yield an
  area-weighted pelvis/spine_01/spine_02 field. Hold the thin belt and lower padding
  coherent, then ease into measured original torso weights above the belt. Lower
  torso fades back to exact original membership at1.12m. Linear skinning matches
  adjacent armor. Only belt, padding and lower-torso weights change; entire R29
  skirt remains exact. Frozen independent calculation: `audit_waist/B_FIELD_PROPOSAL.json`.
* Arms: actual original donor components are mapped by anatomy before fitting.
  Shoulder plates, upper scales and continuous elbow/forearm sleeves are all
  included. Original UV/PBR textures retained; metal tint uses a new shader.
  The original source rig, arm geometry, fists and mace mount remain protected.
  The full old arm and giant sleeve display are hidden; a source-exact hand-only
  subset displays the same fists. Only the small new shoulder underlayer is
  locally fitted to close the armor seam. Its transform is explicitly recorded;
  it is not described as an unchanged source mesh.

See `audit_donor/DONOR_INVESTIGATION.md` and its fitted native receipts for source
component IDs, bind guides and exact fitted subset transforms. Those joint guides
are measured approximations, not an authored rig in the static donor.

## Reproduce the review

Use headless Blender4.4 and the repository's hidden two-thread runner. Work in a
fresh output path; never overwrite a trial. Select exact native input hash from
the part receipt. `run_checked.ps1` checks source existence/hash and archives the
exact recipe before Blender; `checked_entry.py` verifies the loaded file and
executes those archived bytes while keeping the original recipe path for imports.

```powershell
pwsh -NoProfile -File art/lord/varangian_base/donor_arms_r30/run_checked.ps1 `
  -Scene <native-from-receipt> -SourceHash <its-sha256> `
  -Script art/lord/varangian_base/donor_arms_r30/waist.py `
  -Out <fresh-absolute-folder> -Tag <unique-log-tag>
```

Only run `waist.py` on exact R29 or the selected arm-fit hash in
`ARM_FIT_AUTHORITY.json`. It also rejects changed/reweighted waist surfaces and
requires its derived field to equal the independent frozen field. Do not choose
the largest revision number or reuse the already fitted waist as source.

After save completes, run `audit.py` through the checked runner. It compares paired
exact native source/candidate opens and checks all protected original geometry,
UVs, weights outside the declared waist region, whole skirt, upper chest, original
rig/actions/materials, original hands/wrists/clavicles and evaluated lower panels
and grip. This is scoped preservation, not proof of universal human anatomy.

Run `render.py` separately for fresh output names ending `_quarter`, `_left_side`
and `_rear`. Each is a complete60-frame/two-second native carry walk at original
timing, fixed cameras and production lighting/tint. `package.py` verifies all
frame hashes, makes GIFs and all-frame sheets, and checks decoded frame count and
timing. Inspect all views and extremes, not only a GIF's first image.

## Hardening and actual coverage

* `test_signature.py`: actual captured keyed-mesh signatures reproduce the old
  tuple/list comparison failure, then round-trip exactly through the JSON-stable
  helper. Real coordinate, weight and key-hash mutations still fail.
* `test_dispatch.py`: missing source and stale source receipt are rejected before
  Blender starts. Dispatch snapshots tie a running job to the actual recipe bytes.
* Saved-field independent review rejects v1's flaring field and v2's changed
  whole-skirt/upper-chest scope; v3 holds the entire R29 skirt and all919 upper
  torso membership dictionaries. Source guards run at241 half-frame phases.
* Native surface intersections are diagnostics. Concealed garment overlap,
  source deformation and cloth clearance require visual/physical review. Belt
  edge-length activity demonstrates deformation only, not natural fit.

`FAILURE_REVIEW.md` distinguishes failed prototypes, mistakes in the checks, and
what is actually prevented. Keep its evidence when making the next correction.

After author fit review, the next work is an equipped cape solve for this exact
saved model and then per-action fitting. Start each future action from a pinned
accepted native; preserve its own source fist/grip/body controls and run its full
saved motion plus moving multi-angle review. Do not propagate this carry-only
fit by assuming every old action or cloth replay is now valid.

## Research and provenance

The [Blender Armature modifier manual](https://docs.blender.org/manual/en/4.5/modeling/modifiers/deform/armature.html)
explains weight-driven deformation and Preserve Volume. Adjacent waistband
layers here use the same linear mode; changing their weights alone while leaving
different skinning modes would not guarantee matched seams. The
[Data Transfer manual](https://docs.blender.org/manual/en/4.3/modeling/modifiers/modify/data_transfer.html)
describes data-layer mappings; a nearest-surface transfer cannot decide which
limb owns a sleeve. The donor fit uses explicitly named anatomical components
and the preserved arm chain. Manual versions differ from local4.4; relevant
native API features were checked, no runtime upgrade made.

Fantasy Scaled and Viking lamellar armor by nordwar, Chinese armor by ghostnoface,
and Quaternius CC0 body/outfit/animation sources retain their existing provenance
in `CREDITS.md`. Donor raw assets and native binaries remain outside this commit;
no new licensing claim is made. Original source images and failed fits remain
available locally for review.
