# Hoplite review with the approved current look

Author, 2026-09-30: "Ok, let's review all the animations one at a time with the new model's look".

Use the approved trouser-matched sleeves, team-coloured shoulder coat/skirt/shield,
and brushed-steel helmet for every package. Render equipped 3D through the atlas
path. Present one action, wait for its verdict, make any directed corrections,
then proceed. No full sprite build or game install during this review.

Current priority (2026-10-01): **Chi-Rho shield paint variant**,
`../shield_icon_candidate/hoplite_chi_rho.blend`,
`shield_chi_rho_2026-10-01/`; paint appearance pending author review.
Author accepts current animations and R2 three-limb spear climb with "Good"
(review `73e0111`). Alignment to the roughly 30 degree game ladder remains a
later sprite/game fit test. No more animation reviews requested now. Prior
backward-death and ladder review priorities below are historical. Missing
ladder-destruction fall and runtime integration remain separate.

Historical finish review (2026-10-01): author accepts assembled waist/shoulder look in `efb1599`
with **"Perfect"** and requests buckle finish matching helmet. Current
`../buckle_metal_candidate/hoplite_buckle_metal.blend`, `buckle_metal_2026-10-01/`.
Exact existing helmet steel recipe on buckle slot 0; new material appearance
verdict pending. Prior geometry/motion approvals kept. Historical pending
appearance stages below are superseded. Backward death remains the next
unapproved motion after this finish check.

Current correction, 2026-10-01: remove the fake strip under the skirt, narrow the
buckle and make its frame uninterrupted. `../skirt_buckle_candidate/hoplite_skirt_buckle.blend`,
`skirt_buckle_2026-10-01/`. Separate mail slit liner removed; buckle 25% narrower.
Four-angle waist proof and all 16 equipped close/game run phases inspected.
Appearance verdict pending; shoulder covers carried forward without a new
approval. Earlier torso/motion greenlights retained. Backward death remains next
unapproved motion once current outfit corrections are resolved.

Latest direction, 2026-10-01: restoration (`0099b39`) accepted with "Great".
Author declines Knight armor and keeps the torso; current review is basic shoulder
covers joining its front/back plus rounded buckle corners:
`../shoulder_cover_candidate/hoplite_shoulder_cover.blend`,
`shoulder_cover_2026-10-01/`. New parts/fit pending; earlier motion approvals kept.
The narrow strap prototype is superseded; no full atlas/install.

The [approval ledger](../APPROVALS.md) is authoritative. Keep motion greenlights
when refreshing the look; pending appearance media does not reset them.

Latest author steering, 2026-09-30: proceed to unapproved actions. Skip accepted
motions rather than presenting them for another approval. All installed melee
heights and both moat actions were reaffirmed as good in game. The author then
requested the jog explicitly and suggested Quaternius's free animations.
The jog was rejected for bounce. Run round 2's slower cadence and lower carry
are approved ("that'll do", 2026-09-30). Black beard and random bearded/clean-shaven
variety are approved ("That looks good, we'll have them randomly have a beard",
`c88dde5`). Convex fitted helmet round 2 is approved ("That's good", `7295f87`),
`helmet_shape_round2_2026-09-30/`. The separate front mail collar patch is
removed as instructed, 2026-10-01; current assembled look is
`../collar_removal_candidate/hoplite_no_throat_bib.blend` and comparison is
`collar_removal_2026-10-01/`, `5a15b75`; the author approved removal with
"That's good". The additional shoulder-strap request was then canceled in favor
of trying `medieval-guard.zip` torso, shoulder armor, belt and skirt.
The author likes the donor torso style but **rejected round 2** for front/back
arm clipping, torso detachment and the shield wrist folding inward. R3
fitting is `../medieval_guard_candidate/round3/`; package
`medieval_guard_round3_2026-10-01/` proposes broader upper chest/shoulders tapered
toward the belt, seated torso articulation and a straightened walk/run carry wrist.
Original skirt, shortened R2 mail and approved head/beard retained. Existing gait
channels/timing and relaxed-rest hand stay exact; the new carry wrist correction
awaits review. Author calls R3 "better" but requests shield clearance; equipped
preview is `medieval_guard_round3_shield_2026-10-01/`. Shield board still contacts
lower left shoulder lames. Author now requests removal of the shoulder pieces and
their belts. R4 (`medieval_guard_round4_2026-10-01/`) removes those parts,
retains torso/waist belt exactly and restores cloth underneath. Board/armor crossing
is zero in 65 samples; cloth/band contacts remain. **R4 overall donor fit REJECTED**
(2026-10-01): "not really working at all". The costume needs a replacement direction;
R4 stays frozen as rejected history. Author asks to return to the previous torso.
**Current:** `../torso_restore_candidate/hoplite_original_torso_restored.blend`,
original quilted torso/tunic/belt restored exactly; donor assembly absent.
`torso_restored_2026-10-01/` shows the restoration with shortened mail and R3 wrist
retained. Existing motion approvals stay intact. Backward death is the next
unapproved motion after this costume restoration.

| Order | Action | Current review status |
|---|---|---|
| 1 | Walk, with halfway poses | **APPROVED**, current look and B3 motion: "Walk is excellent", 2026-09-30; `walk_round2_2026-09-30/` |
| 2 | Idle / alert | **APPROVED** motion; skip repeat review |
| 3 | Relaxed rest D3 | **APPROVED** motion; skip repeat review |
| 4 | Melee level | **APPROVED in game**, author reaffirmed 2026-09-30; skip repeat review |
| 5 | Melee upward | **APPROVED in game**, same verdict; skip repeat review |
| 6 | Melee downward | **APPROVED in game**, same verdict; skip repeat review |
| 7 | Dig | **APPROVED motion in game**; shovel/dirt brightness polish open |
| 8 | Fill (reverse dig) | **APPROVED motion in game**, author reaffirmed 2026-09-30; same prop brightness polish |
| 9 | Backward death | Current animation work accepted 2026-10-01; ladder now priority |
| 10 | Backward death with arrow | Current animation work accepted 2026-10-01 |
| 11 | Forward death | Current animation work accepted 2026-10-01 |
| 12 | Celebrate / cheer | Current animation work accepted 2026-10-01 |
| 13 | Jog / run | **APPROVED** `run_round2_2026-09-30/`, `4e8cd0f`: slower 900 ms cycle and lower right-arm/spear carry, "that'll do", 2026-09-30; not installed. B3 jog stays rejected. |
| 14 | Ladder climb | R2 motion APPROVED (73e0111); approximately 30 degree game-ladder alignment deferred; active review now shield Chi-Rho paint |

The ladder-destruction fall is missing and cannot be reviewed yet. The requested
smoother/slower melee is an unfinished improvement to existing attacks. Keep
those gaps visible; do not silently label them finished after this review.
The shovel and carried dirt were too bright (author, 2026-09-30); track their
material/render correction separately from the accepted dig/fill motions.

The walk's 1.2-second cycle is the inferred Pikeman movement cadence, not a new
live speed measurement. Clips include both its native and halfway poses.

### Hoplite ladder R2 update — 2026-10-01

R1 conditionally liked; author asks to lower the unnatural left elbow and try
right-hand spear carry with three remaining climbing limbs. Preview ladder is
allowed for situational awareness. R2 keeps current approved look/fingers and
ascent, lowers the elbow around preserved grip targets, carries the spear upright,
and moves the right foot after the left hand lands. Stowed shield is 40mm farther
back for sleeve clearance. 48 sampled equipped contacts and fresh preservation
checks; full close/left-side/game review package at
`art/hoplite/review/ladder_round2_2026-10-01/`. R2 author verdict pending. Earlier
approvals remain; native ladder route, arrival/descent and missing fall separate.

### Current acceptance / shield variety — 2026-10-01

Author accepts R2 three-limb spear climbing with "Good", review commit `73e0111`, and says
current animations are complete. Angled game ladder is approximately 30 degrees;
its exact projection/reference axis and sprite alignment still need a later fit
test. Freeze approved motion; no further animation review requested now.
Current active review is the Chi-Rho shield paint variant:
`art/hoplite/shield_icon_candidate/round2/hoplite_chi_rho.blend`,
`art/hoplite/review/shield_chi_rho_round2_2026-10-01/`. Author supplies a downloaded
sign: gold, original proportions, surrounding shield field team-colored.
Original PNG packed unchanged at uniform physical scale. Round 2 appearance
verdict pending; ivory round 1 is superseded.
All geometry/rig/UV/mounts and current motions preserved. Author will supply other
shield designs for variety. Stable random assignment and final atlas/runtime fit
remain separate; this does not create missing ladder-fall/top-arrival clips.


### Gold Chi-Rho accepted / two reference patterns - 2026-10-01

Author: "Good work, this will do." Gold Chi-Rho round 2 (`a67a16e`) approved;
preserve its original proportions, gold paint and team field. New user references
show a flower with a pale outlined border and a crescent/eight-point star with
a navy border, partially obscured by spatha/straps. Active material-only review:
`art/hoplite/shield_icon_candidate/patterns_round1/`,
`art/hoplite/review/shield_reference_patterns_2026-10-01/`.
Reconstruct motifs from symmetry; retain current shield shape and team field.
New patterns pending appearance verdict. Existing look/motion approvals retained.


### Flower/crescent accepted / two cross patterns - 2026-10-01

Author approves both preceding patterns with "excellent" (`e173da6`). Gold
Chi-Rho, flower/border and crescent/star scenes remain frozen and approved.
Requests tetragrammatic cross from Downloads/images4.jpg plus cross with four
disks from Icon Bearer's current standard. Active material-only review:
`art/hoplite/shield_icon_candidate/patterns_round2/`,
`art/hoplite/review/shield_cross_patterns_2026-10-01/`.
Use original reference orientations and exact existing banner emblem proportions;
gold paint over team field. New appearances pending, motions remain approved.


### Upright team-colored star shield - 2026-10-01

Author supplies `Screenshot 2026-10-01 174839.png` and asks for a team-colored
version of the tilted design. Additional material-only variant:
`art/hoplite/shield_icon_candidate/star_pattern_round1/`, review at
`art/hoplite/review/shield_star_team_2026-10-01/`.
Upright symmetric dark eight-point star with gold scallops/outer stripe;
field and darker border band both follow team color. This color split is the
candidate interpretation and awaits appearance verdict. Original screenshot,
shield geometry/UV/rig, all other materials and motion files unchanged.
Red/blue close comparison, four full-body angles and all eight native facings
inspected; fixed-color pixels differ by at most one RGB level across teams.
Prior three motif approvals and look/motion approvals retained; both preceding
cross variants remain pending until the author's ambiguous approval is clarified.
Stable random selection and production sprite/runtime work remain separate.


### Star readability correction - 2026-10-01

Author: "Excellent, can you make the star pattern a bit lighter and clearer
against the team color?" Round-one star pattern (`1e261e3`) accepted subject
to this requested color correction. Current material review:
`art/hoplite/shield_icon_candidate/star_pattern_round2/`,
`art/hoplite/review/shield_star_lighter_r2_2026-10-01/`.
Only two star tones become lighter blue-gray; physical shape, facets, gold,
artwork alpha, band shade, team mask, all shader graphs, geometry and motions
remain exact. Frozen round-one scene retained. Matched before/after red and
blue, four body angles and all eight native facings inspected. New tone verdict
pending; preceding motion/look and other emblem verdicts remain in force.


### Final art acceptance / game-ready export - 2026-10-01

Author: "excellent, I think that's all the patterned variants and that covers
every animation, the next step is to get it all game-ready". All six patterned
shields are APPROVED, including both crosses and lighter star round 2 (203a225).
Current walk, run, alert/rest, dig/fill, melee heights, celebrate/deaths and ladder
climb are accepted; preserve their existing source motions and completed look.
Author now authorizes final export and game integration. Both beard choices and
stable per-soldier shield variety are included. Plain shield remains an option.
Export work is isolated in shcde-byzantine-mod-hoplite-game-ready, under
art/hoplite/game_ready_r1/. Native ladder fit/descent/destruction behavior still
needs game validation; a missing dedicated fall action is not claimed to exist.
Existing spear audio remains. The earlier shovel/dirt brightness correction is
included as a bounded material export change, with dig/fill motion untouched.

### Complete sprite package installed - 2026-10-01

All fourteen shield/beard appearances are exported: 29,540 frames, 84 tracks.
The requested R3 crosses were previewed before export; earlier approvals remain
recorded above. Every atlas PNG decoded, all slots/pivots and masks passed, and
pixel round-trip/page/table hashes passed. The runtime checked the complete
package with the current shared mod assets and built with zero warnings/errors.
The Hoplite update is installed with stable saved-ID appearances and the accepted
run playback. Other units, configuration, speech and custom spear impacts compare
unchanged. Actual game launch/playback and angled ladder fit remain untested;
LadderMode remains Off. No separate fall clip is claimed.
Package, evidence, previews, installation receipt and rollback details:
`art/hoplite/game_ready_r1/RELEASE.md`.
