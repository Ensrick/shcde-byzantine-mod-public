# R89 — Border Rider mantle on approved forward riding motion

Stopped at the author's request, 2026-10-05. Review draft, not approved,
exported or installed. See the [Claude hand-off](../../CLAUDE_HANDOFF_2026-10-05.md)
for exact scope, remaining defects, audit failure and rejected trials.
R80–R87 riding and R88 stationary shooting approvals remain unchanged.

## Current review

- [Complete four-second loop, repeated three times](riding_loop_cloth.mp4).
- [GIF](riding_loop_cloth.gif), [back/quarter phase comparison](riding_loop_cloth_phases.jpg).
- `riding_shot_receipt.json`: raw six-cycle native physics candidate.
- `riding_loop_receipt.json`: explicit 3D adjacent-cycle loop fit.
- `riding_loop_media_receipt.json`: native-frame and output hashes.

This covers **one forward riding shot**, using R60 waist-length mantle,
R90 teardrop Chi-Rho shield and existing 6.5 cm rearward slung-spear allowance.
Stationary cape, other aims/actions and variants remain untested here.

90 settling frames plus six 120-frame cycles produce 811 raw cloth samples.
Wind/turbulence/pressure disabled. Segmented source-body hulls and exact equipment
have enabled two-sided collision. Input garment opening is widened/ray-fitted
before physics; original body/fingers/motion are preserved.

Raw seam 61.962 mm, maximum armor crossings 133 triangle pairs. Display loop blends
adjacent same-phase native cycles in **3D**, preserving raw source, giving zero
seam and unchanged pins. Maximum deviation 103.238 mm. Loop armor crossings peak
148; arms/horse/spear/quiver/shield contacts zero. Collar/shoulder clearance is
unfinished. This is not pure raw physics and has no new author approval.

Fresh-saved audit matched all 811 raw keys to NPZ, then stopped on evaluated vs
original material pointer equality for Arms. Matching names are not a completed
preservation audit. Resolve semantic equality without bypassing the guard; no
saved-audit success receipt exists. Loop saved-file audit is also pending.

**R89b (2026-10-05, Claude): both fresh-file audits now pass.** Cause confirmed:
`verify_mantle_r89.py` compared each display's material with the depsgraph's
evaluated copy, which is a different pointer for every material. New
`candidates/shared_mount/verify_mantle_r89b.py` requires each display slot to be
the identical datablock as the source object's effective slot (evaluated
`.original` and the original object's slots), equal polygon material indices,
and records node/image signatures; every other guard is kept.
`riding_shot_saved_audit.json`: candidate hash matches its receipt, 811 keys
exact (0.0 m), 13 enabled colliders, 24 protected displays with materials and
UVs preserved. `riding_loop_saved_audit.json`: 121 loop keys exact, raw 811-key
display inside the loop file still exact against the raw NPZ, same 24 displays.
Still open: clean rebuild of the refactored capture/loader (the scripts write
over these scenes and receipts in place, so a rebuild check needs redirected
output), collar/shoulder clearance, author review.

## Native local files

`_work` is ignored and a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r89_work` on this host.

| File under `_work/segmented/` | Purpose |
| --- | --- |
| `riding_full_cycles6.blend` / `riding_full_cycles6_native.npz` | Current raw native solver/cache and samples |
| `riding_loop_fit.blend` / `riding_loop_fit.npz` | Current explicit loop display and samples |
| `riding_loop/` | Native back/quarter frame bank |

Raw display `BR_R89_Native_Cloth_Display` has 811 keys; loop display
`BR_R89_Loop_Fitted_Cloth` has 121 including endpoint. Large blends/NPZ/frames/bphys
are local ignored dependencies. Another host needs transferred/rebuilt prior
source scenes and scratch. Do not fill C: with these caches.

## Intended rebuild sequence — final refactor not exercised

Use `art/varangian/gear/run_blender.ps1` headlessly from repository root,
Blender 4.4, one owned process at a time. No desktop/game/Steam launch.

1. `mantle_motion_r89.py -ScriptArgs riding_shot`, starting with
   `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
   Now captures only protected full action and garment seed, writing
   `_work/segmented/riding_shot_capture.blend` and its capture receipt.
2. Open that capture with `refit_saved_mantle_r89.py -ScriptArgs full` to fit the
   garment/bake six cycles. Loader requires matching capture hash. Existing
   fallback `_work/riding_shot.blend` is the rejected broad-hull scene whose exact
   frozen actors are reused, hashed in `rejected_full_hull_receipt.json`.
3. Open `_work/segmented/riding_full_cycles6.blend` with `loop_mantle_r89.py`.
4. Python `compose_mantle_r89.py riding_loop` composes existing native frames.
   Complete preservation/contact audits before export.

The clean capture split and updated loader were parsed but **not rerun after
refactoring**. Existing generated raw/loop scenes are review evidence; do not
advertise a verified clean rebuild. The archived first capture/solver script in
`diagnosis/` documents a rejected attempt.

Exact UV/material assignments and topology-changing string samples are retained.
Garment `BR_R58_Team_Tint` retains cloth roughness/noise/bump. Original fist/joint
guards passed 121 source-action samples. Numerical checks do not establish visual
approval. See the hand-off for detailed measurements and remaining work.
