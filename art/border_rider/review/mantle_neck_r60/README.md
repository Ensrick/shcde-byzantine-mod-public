# R60 — tighten mantle neckline

2026-10-03. Author: “it needs to be tighter around the neck area. We have new
research on animation that may be of use. Review that for context and follow it.”
**Stationary fitting candidate; author review pending; not installed.**

## Context applied

Read root/art AGENTS, `reference_workflow/RUNBOOK.md`, `VALIDATION.md`, `AUDIT.md`,
`research/combat_reference_catalog_2026_10_03.md`, the combat guide's short method,
and relevant modeling/animation procedures. Ran the workbench `doctor`, Border
Rider `routes`, and `sources --query Idle`. Three installed donor sources passed
their availability/hash checks. The dated Border Rider route was stale; current
`CURRENT_ART.json` and the R59 receipt resolve the actual fitting source.

Applied the workflow's actual-geometry identification, immutable source, bounded
correction, contact/preservation measurements, fixed production-camera/light
comparison and separate author-review status. This request changes a garment
fit, **not a whole-body action**. No donor clip was substituted, no body joints or
fingers changed, and no completed riding/combat animation is claimed. For later
motion authoring, use the installed whole-body donor/reference process rather
than unrelated per-joint rotations. Mounted donors remain a documented gap.

## Correction and evidence

Source: R59 waist fitting, exact path/hash in `receipt.json`. Preserve R59 and
the accepted R56 death and R47 melee sources. `source_probe.json` identifies the
visible neck surface (nonempty 586-vertex height/center region), sewn edge and
existing row positions. `neck_before_*.png` shows the original fit directly.

Fit the sewn neckline to radial hits on the actual visible hood/neck, with 11mm
pattern clearance. A narrow edge raises 18mm from the shoulder shelf. Blend that
change into only the first five radial rows (185 vertices). Keep front fabric
tips fixed at the clasp, the remaining lower 490 pattern vertices identical to
R59, and all body/equipment/material data unchanged. Sewn edge width decreases
from about 0.442m to 0.353m. This is a measured local fit, not a universal collar
rule. The wardrobe and source posture remain inherited review candidates.

Rebake 61 native Blender gravity-cloth frames with actual collision modifiers
enabled on the inherited segmented body/arm/horse/shield collection. No wind or
turbulence. Preserve exact native samples as the display; don't inflate frozen
cloth to conceal collision setup. Final contact diagnostics and exact coverage
are in `receipt.json` / `saved_checks.json`. Triangle-pair counts are not depth or
volume-containment proof. Original solver exclusions (self, spear and quiver)
remain, with real equipment surfaces still screened.

Review files: `mantle_four_views.jpg`, `neck_before_after.jpg`, native PNGs.
All model pixels are native Cycles renders under the existing unit lights.
The source and candidate are separate; multi-angle appearance review remains
distinct from the fresh-saved preservation audit and numerical contact tests.

The new workbench was exercised on the actual candidate: native inventory
confirms `AnimalArmature` plus `Shared_Humanoid_CC0_Rig`. Its unfiltered `preserve`
report correctly fails because all-mesh equality includes the intentionally
changed cloth coordinates/cache keys. It also flags three unpacked Warrior
images as outside its pixel coverage. The raw report is retained separately at
`art/reference_workflow/cases/br-mantle-neck-r60/preservation.json` and its durable
local copy `workbench_raw_preservation.json`; do not call
it a passing preservation certificate. `semantic_preservation.json` applies
the same snapshot comparator with only the two intended cloth meshes excluded,
keeps their object parenting/transforms protected, and directly hashes the
three external images' loaded pixels. Exact new cloth samples are verified by
the separate native audit. This is a garment correction, not a workbench
complete-action case or general animation validation.

## Reproduce

From the repository root, run `art/varangian/gear/run_blender.ps1` with
`-Script art/border_rider/candidates/shared_mount/mantle_neck_r60.py`:

- `-ScriptArgs probe` on the R59 native scene for neck measurements/before views.
- `-ScriptArgs build` on that same unchanged R59 scene for the bounded correction.
- `-ScriptArgs audit`, then `render`, on the saved R60 native scene below.
- `-ScriptArgs semantic-audit` on R60 for the scoped saved-data/texture check.

R59 input: `review/mantle_waist_r59/_work/Border_Rider_Chest_Clasp_Mantle_R58_WAIST_FIT_DRAFT.blend`.
R60 output: `review/mantle_neck_r60/_work/Border_Rider_Chest_Clasp_Mantle_R58_NECK_FIT_DRAFT.blend`.
The inherited filename prefix is the reused solver, not the current review ID.
Run `compose_mantle_neck_r60.py` with Python/Pillow afterwards. One owned headless
Blender job at a time; no desktop or game launch. Animated chest binding, motion
cloth caches, sling regeneration, team export and shooting-shield correction
remain pending. No sprites or runtime installation in this correction.
