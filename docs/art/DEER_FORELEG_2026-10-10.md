# Deer foreleg landing correction — review pending

Companion **L-28-LEG**, parent L-28-ANIM / main C-LAND-03, all OPEN.
Author rejects rapid front-leg return in the animal preview, specifically idle
and walk and reportedly other animations. This is an offline motion failure;
no installed-game acceptance is inferred.

Investigation and current isolated R3 candidate are documented in
[`art/animals/deer_leg_timing_r1/README.md`](../../../shcde-landscape-themes/art/animals/deer_leg_timing_r1/README.md).
The original pole-free three-link IK changes bend branch sharply. The correction
uses native lengths and a consistent elbow plane, separately retargeted hoof
rotation, dense keys and actual saved-skin contact checks. Deer Idle and Walk
keep the original complete 101/36-frame cadence and full-body motion.

Failed baseline is RED for turn/return/local foreleg stretch; R3 passes the same
saved-scene regression. The complete two-angle before/candidate comparison is
`Downloads/Byzantine Deer Foreleg Review R3/index.html`, with frame stepping and
slow playback. Verification/receipt hashes are recorded in the companion art
directory. The author must review the motion; numeric limits cannot certify a
natural gait. Original 55 action curves, body/rest data, approved deer/stag R4
rest scenes/GIFs and all 182 checked old app/media files remain unchanged.

Other standing idles, grazing, gallop, falls, stag/fawn and native mapping/export
remain open. Original Walk has a localized hindquarter skin stretch of about
7.65x, preserved and explicitly recorded, not hidden by a passing percentile.
No game/runtime/installer/desktop change. Source licence restrictions remain:
WildMesh deer CC BY-NC 4.0, Quaternius donor CC0, original recipes UNDECIDED.
