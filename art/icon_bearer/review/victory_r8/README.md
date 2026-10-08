# Icon Bearer cheer: banner correction and a little more effort

Author direction,2026-10-08: “The banner has some strange physics thing, try
again, with more natural movement”; “A little bit more effortful movement.”

Current proposal R11; this correction case keeps the folder name `victory_r8`.
Review `CURRENT.json`, full four-view motion and the separate close-banner
motion. Author approval is pending. No sprite export, game installation or
desktop control occurred in this correction.

R11 scene SHA256 `f0713e4e77c94c485644f65ebf6ce98bcd6c45297eaaaa86796813246970c067`.
Saved checks: both sword/standard peaks101/133, offset0; preserved32 meshes,
rest rig, fingers, palm mounts, limb lengths and planted feet. Blade/body/gear/
cape contacts0; banner/helmet contacts0 across70 equipped poses. Cape has a
small sewn right-shoulder edge overlap (maximum12 triangle pairs at98/100,
plus4 at134/136); minimum one sewn corner in each of28 located pairs. This
is retained for review, not called collision-free. Hanging ratios remain1.0
for all three banners; exactly one native-conforming print is visible.

## What changes

- Same complete two-pump CC0 Knight Cheer adaptation; sword and standard peak
  together. More chest/head movement and standard travel express effort.
  No finger posing, palm/socket displacement or foot/root translation.
- Hide obsolete `IB_R45_Conforming_Eagle_Print`, preserving it as the binding
  source. Only the new print conforming to native cloth is drawn. The duplicate
  previously stayed behind when the fabric moved.
- Preserve original fabric,70/14/14 full sewn pins, ornament cages/colliders and
  the original cape recipe. Preserve the stable original banner settings:
  soft support0.20, Wind65/Flow1/noise0, quality14/collision4,
  air damping4/bending damping2. Source and cape fields remain unchanged.
  Fresh native caches, no output filtering, projection,
  painted motion or post-bake animation blending.

This is supported native cloth, not unrestricted free cloth. Ornament cages
are preserved proxies with rigid display followers. Their stiffness group
name “Gold cage mass and cuff” does not establish separately variable vertex
mass; do not claim physically calibrated pendant weights.

## Failed trials and diagnosis

R7 is frozen at commit `15eba982`, scene SHA256
`06a336f4fa73cf26c52f387c3fefdfa3fc0b92fb3394ab7d4372fe7687f8f972`.
[Historical review](../victory_r6/CURRENT.json) records author changes requested.
Its group named “Only actual crossbar sewn edge” actually contains0.20 goals
on main1463 and side329/329 free vertices as well as full top pins. Names are
not a constraint audit. This support affects movement but does not by itself
prove the cause of the author's original complaint.

R8 removed those goals and reduced Wind65 to12. Constraint checks passed;
pixels failed: upward-bunched cloth and two eagle prints. Late native hanging
drop was only5.1%/29.8%/4.4% of original main/left/right drop. Frozen scene
SHA256 `f5c3d6aad815d54e120a35414156798e19cbac0cecd573f4bef642598fc5a8f2`.
R9 hid the old print and used Wind0.5; one-print passed but hanging still
failed at3.4%/1.2%/47.0%. Frozen R9 scene SHA256
`cdecf3909fa32dfe246d0fa085a9de746659803c0d74914f79fda05e74f9e3ea`.
Both scenes, caches and executed recipes remain in the local archive; both
display RED reports are retained here. Neither was published as usable.

R10 half-strength support also failed main-banner recovery at30.4% original
drop; side cloths stayed at95.2%/88.5%. Frozen scene SHA256
`77ba65801494a2a35c2d2f23b3c9a40b26640272dd672881d5ca6c0f421cf77e`.
Its actual display RED report and executed recipe are preserved too.

R9 gravity is enabled at(0,0,-9.81); pressure/internal/sewing springs are off.
An isolated main-banner zero-wind probe still bunched. The three-material
diagnostic reached its600s limit; caches are retained but unfinished trials
are not accepted evidence. This rules out wind as the sole cause, without
establishing an exact solver defect. Checking the actual R7 source finally
separated material stability from the display defect: all three cloths retain
100% original hanging drop, while the duplicate-print check fails. Thus R11
preserves that stable native recipe and fixes the stale drawn master. Its
complete new motion still needs saved-geometry and pixel checks. Do not alter
a working solver to repair a display-layer bug or assume soft support is wrong
merely because it is present. The exact cause of free-trial bunching is unresolved.

## Reproduce and verify

Use headless Blender4.4 via `art/varangian/gear/run_blender.ps1`. `REVIEW_ROOT`
is the local archive linked by `art/icon_bearer/final_scenes`. Start in a fresh
`REVIEW_ROOT/icon_bearer_victory_r11` output folder.

1. `build_victory.py --source REVIEW_ROOT/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend --out OUTPUT`.
   Donor: KayLousberg CC0 `Knight.glb`/`Cheer`, full source0–50; source SHA and
   audition are in `body_receipt.json`. All32 source meshes,65 bone rest matrices,
   native palms/fingers/feet and other approved actions persist.
2. On INPUT run synchronization and floor checks, then
   `bake_cloth.py --physics-reference=REVIEW_ROOT/icon_bearer_free_cloth_r83f/physics_receipt.json --cape-sleeve-colliders --cape-scabbard-collider --ground-collider --settle-drag --settle-cape-only`.
   The wrapper patches the hash-pinned shared recipe in memory with unique
   assertions and retains the complete executed recipe. It never edits the
   shared helper. Keep each LOCAL scene beside its matching caches.
   INPUT is rewritten during baking; its body SHA records the earlier build
   stage. The frozen LOCAL SHA is the authority for this completed preview.
3. Reopen LOCAL: `check_banner_goals.py --report OUTPUT/banner_goals.json --expect PASS`,
   `check_banner_display.py --report OUTPUT/banner_display.json --expect PASS`,
   saved synchronization and full equipped audit. Check preserved original0.20
   support/material, top pins and original fields. Require one drawn print and at least65%
   original hanging drop in late recovery. This permissive action-specific
   threshold rejects observed bunching, not ordinary folds; it does not certify
   cloth quality or collisions.
4. Render `render_victory.py --out OUTPUT/frames` and a separate
   `--banner-close --out OUTPUT/banner_frames` pass. Review all69 phases from four
   angles and close-up, including1.5s settling. Compose actual rendered frames
   only. Media hashes, saved audits and both self-reviews must agree before
   `record_review.py --scene-dir OUTPUT --apply-ledgers`.

Process correction: inspect weights/forces, inventory all prints, retain failed
trials, and check saved geometry plus every decoded phase. Numerical PASS is
never natural-motion proof or author acceptance. Eight-facing/mask export,
exact-GM209 developer Cheer and guarded live acceptance remain separate open
tasks under I-11/U-ICO-11.
