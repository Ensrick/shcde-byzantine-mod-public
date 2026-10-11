# Hoplite approval ledger

This is the current authority for the author's Hoplite greenlights. Preserve
earlier approvals when refreshing the costume or render process. A new-look
preview checks appearance; it does not erase an accepted motion. Reopen a
motion only after a motion edit, a visible regression or the author's request.
Keep gameplay integration and missing actions separate from art approval.

## Accepted work

| Item | Accepted version and evidence | Current-look review | Separate remaining work |
|---|---|---|---|
| Walk, including halfway poses | B3 `actions/b3/walk.json`. Earlier direction, 2026-09-26: keep the current walk as the slower gait (recorded in [round 1 notes](review/walk_round1_2026-09-30/changes.md)). Reaffirmed here, 2026-09-30: **"Walk is excellent"**; author recalls it already being fine. | **Approved**, [round 2](review/walk_round2_2026-09-30/changes.md), render/package commit `042b40a`; all 32 poses. Source/model/config hashes are in the package receipt. | None for this reviewed walk. |
| Idle / alert | Unchanged B4 private alert with separately labeled B3 native fallback. Delivered in `86eaf7d`; author, 2026-09-30: "Good, I think we've got all his animations complete then". Accepted for that delivered action, not blanket approval of unseen actions. | Current look accepted with "I think we're good", 2026-10-01; **motion approval retained**. | New-look appearance check only unless a regression is found. |
| Relaxed rest | D3 `actions/b6_rest_relaxed/D3/rest.json`, build `229513c`; author, 2026-09-30: **"That's excellent, I like it"**. Atlas-path package `d82dbcb`. | Current look accepted with "I think we're good", 2026-10-01; **motion approval retained**. | Final renderer must apply per-phase left fingers; details in [rest notes](actions/b6_rest_relaxed/README.md). |
| Dig and fill | Installed B4 `actions/b4_dig/dig.json`, including reverse-played filling. Earlier digging acceptance is recorded in [ISSUES H-04](../../ISSUES.md). Author reaffirmed both, 2026-09-30: **"Last I checked moat filling/digging was good"**. | **Both motions approved in game**; skip repeat motion approval. | Shovel and carried dirt brightness polish remains open; preserve the accepted motions. |
| Melee level / high / low | Current installed attacks: B3 `actions/b3/melee*.json` with B4 reach at phase 4. Author reaffirmed in-game approval, 2026-09-30: **"Last I checked, it was great in game for all melee, high low, level all"**. | **All three motions approved in game**; no repeat approval required for the sleeve-only change. | The separate smoother/slower B5 candidate remains unfinished and unapproved; it does not invalidate the accepted attacks. |
| Sleeve colour | Sleeves match trousers; shoulder coat stays team-coloured. Comparison `3b54c1e`; author, 2026-09-30: **"Oh, that's much better"**; approval recorded in `4f74105`. | **Approved** and used in walk round 2. | Apply the approved recipe to subsequent review packages and the eventual final build. |
| Darker team colour | Author-approved Archer-like darker colour, recorded in [ISSUES H-02](../../ISSUES.md). | Carried forward in the new-look walk. | Preserve it in final art. |
| Run | Free `Sprint_Loop`, round 1 gait `bac5f4d`; slower/lower-carry [run round 2](review/run_round2_2026-09-30/changes.md), `4e8cd0f`. Author, 2026-09-30: **"that'll do"**, accepting the delivered revision. | **Approved**, including 900 ms cadence and lower right-arm/spear carry. | Runtime travel matching and gait switching remain open; appearance experiments preserve this approval. |
| Optional black beard / random variety | [Beard round 1](review/beard_round1_2026-09-30/changes.md), source/package `c88dde5`. Author, 2026-09-30: **"That looks good, we'll have them randomly have a beard"**. | **Black beard and bearded/clean-shaven random variation approved**. | Fixed saved appearance per soldier; precise frequency not specified. Final dual art sets and runtime selection/save-load wiring remain open. |
| Convex fitted helmet | [Helmet round 2](review/helmet_shape_round2_2026-09-30/changes.md), source/package `7295f87`. Author, 2026-09-30: **"That's good"**. | **Approved** curved crown and closer fit. Round 1 remains superseded. | Carry this shape into both final appearance variants. The subsequent collar-patch question is separate. |
| Front collar patch removal | `collar_removal_candidate/hoplite_no_throat_bib.blend`, source/package `5a15b75`. Author, 2026-10-01: **"Remove it"**, followed by **"That's good"**. | **Approved** removal of the separate `Byzantine_Mail_Gorget`; helmet mail remains. | Carry into subsequent costume candidates. |
| Original torso restored | `torso_restore_candidate/hoplite_original_torso_restored.blend`, `0099b39`; author requests pre-donor torso, then **"Great"** (2026-10-01). | **Restoration approved**; quilted cuirass/tunic/belt, shortened mail and current wrist retained. | Narrow shoulder straps held; Knight option declined. Assembled shoulder covers and waist accepted in efb1599; helmet-matched buckle finish accepted in 3b2dada. |
| Current assembled original torso / shoulders / waist | `skirt_buckle_candidate/hoplite_skirt_buckle.blend`, `efb1599`, [review](review/skirt_buckle_2026-10-01/changes.md). Author, 2026-10-01: **"Perfect"**, then requests helmet-matched buckle material. | **Delivered assembled look approved**, including shoulder covers, removed slit liner and 25% narrower continuous rounded buckle. | Buckle finish later accepted in 3b2dada; prior geometry and motions retained. |
| Finished look and current animation work | Author, 2026-10-01: **"Ok, I think we're good, I like all the animations"**, then explicitly resumes ladder climb. Finished model `buckle_metal_candidate/hoplite_buckle_metal.blend`, `3b2dada`. | **Current look / buckle finish and current animation work accepted**. Earlier individual greenlights retained. | Ladder R2 motion subsequently accepted (73e0111); angled game-ladder fit deferred. Shield paint is now active review. Missing ladder fall, rejected experiments and runtime integration remain separate; no new atlas approval. |

Historical baseline acceptance also covers the installed size, smaller chest
arrow and alert facing ([CURRENT_STATUS](../../CURRENT_STATUS.md), Hoplite
baseline row). It is not evidence of an individual verdict on every death
animation. The author's 2026-09-30 clarification establishes acceptance of all
installed melee heights. The separate smoother/slower candidate is not covered.

## Reviews and gaps still open

| Item | Status |
|---|---|
| Shoulder coverage / buckle corners | Author keeps original torso and declines Knight armor; requests basic shoulder parts wrapping chest to back, plus rounded buckle (2026-10-01). `shoulder_cover_candidate/hoplite_shoulder_cover.blend`, [preview](review/shoulder_cover_2026-10-01/changes.md). Initial appearance/fit was pending; assembled version later accepted with **"Perfect"** in `efb1599` (see accepted work). All existing geometry except buckle frame and all motion data retained. 65 sampled poses: armor anchors <=5.001 mm; no new shoulder/helmet/shield contacts; cloth/arm seam contacts remain. |
| Skirt strip / buckle width correction | Author requests removal of under-skirt armor strip, narrower buckle and continuous frame (2026-10-01). `skirt_buckle_candidate/hoplite_skirt_buckle.blend`, [preview](review/skirt_buckle_2026-10-01/changes.md). Separate mail slit liner removed; buckle 25% narrower, 104 to 78 mm. Other geometry/rig/UV/modifiers/material inputs and action hashes exact. Four angles and all 16 equipped close/game run phases inspected. **Approved with "Perfect"**, 2026-10-01, `efb1599`; prior motion approvals retained. Author then requests matching helmet steel finish. |
| Buckle metal finish | Author requests buckle material matching helmet after accepting waist geometry (2026-10-01). `buckle_metal_candidate/hoplite_buckle_metal.blend`, [preview](review/buckle_metal_2026-10-01/changes.md). Exact existing Metal009 brushed-steel recipe; only slot 0 changes, packed maps. Reopened shader/scope audit; four same-pose angles, native-size proof and all equipped close/game run phases inspected. **Approved** with "I think we're good", 2026-10-01, `3b2dada`; geometry/motion greenlights retained. |
| Shovel / carried dirt brightness | Author, 2026-09-30: "The only issue I recall is the shovel and dirt was a bit too bright". Reduce their apparent brightness in a separate material/render pass; dig/fill motions stay approved. No colour correction or new verdict yet. |
| Smoother/slower melee candidate | B5 work remains unfinished; the existing installed attacks are approved. |
| Death back / arrow / forward | Earlier individual verdicts were not recovered; author now accepts current animation work with "I like all the animations" (2026-10-01). Preserve current versions; ladder review takes priority. Smaller arrow appearance already accepted. |
| Celebrate | Covered by author acceptance of current animation work, "I like all the animations", 2026-10-01; preserve current version. |
| Run integration | **Run round 2 art approved** (`4e8cd0f`): 900 ms cycle, right-hand target lowered 15 cm, spear 40 degrees forward from vertical. Old B3 jog stays rejected for excessive bounce. Runtime travel matching, gait switching and final atlas installation remain open. |
| Medieval guard torso | Torso style liked; R2 rejected for clipping/detachment/wrist. R3 "better" conditional on shield clearance; equipped check showed board contacts at lower left pauldrons. **Author rejects the donor shoulder pieces and attached straps, requests removal (2026-10-01).** [Round 4](review/medieval_guard_round4_2026-10-01/changes.md), `medieval_guard_candidate/round4/`, removes that assembly and restores original cloth underneath; torso/waist belt exact, gaits/fingers/R3 wrist/head/skirt retained. **R4 rejected overall (2026-10-01): author says donor torso/parts are "not really working at all".** Limited board/armor checks do not establish convincing garment fit. Keep R4 as rejected history. **Author requests the pre-donor torso restored** (2026-10-01); `torso_restore_candidate/hoplite_original_torso_restored.blend` restores the original quilted cuirass/tunic/belt exactly. [Restoration preview](review/torso_restored_2026-10-01/changes.md); later shortened mail, R3 wrist and motion approvals retained. Restoration approved with "Great" (2026-10-01); shoulder straps on hold during Quaternius chest-armor inspection. Board/armor pairs were zero in 65 samples; cloth and forearm-band contacts remain. Source attribution and remaining-action checks stay open. |
| Ladder climb | **R2 motion APPROVED**, author "Good", 2026-10-01, review commit `73e0111`. Lowered left elbow, upright right-hand spear, split support events, back shield 40 mm farther out. Author describes game ladder at about 30 degrees; **angled ladder/sprite fit remains deferred and unproven**. Current animation work accepted. Runtime route separate. |
| Ladder-destruction fall | Missing; must be authored before review. |

## Existing spear-combat audio

Author, 2026-09-30: "I also downloaded/created custom sound effects for spear
combat". Preserve those supplied assets and the existing integration. Six
`wooden_spears_in_com_*.wav` sources remain in Downloads; the existing pack uses
four distinct sources, cropped to four 0.4-second impact cues. See
[sound recipe and route](../sfx/README.md) and
[exact source/crop manifest](../../runtime/preview/out/audio/SpearImpacts.json).

The local pack and installed `ByzantinePreview/SpearAudio/SpearImpacts.dat`
were hash-matched on 2026-09-30:
`E691A71563A79D782E7EDB95D24F3141B6D499551F7F68CEB93439886B790FFD`.
The runtime queues Hoplite/Pikeman impacts at the native melee contact counter
3, alongside the original pain/death audio. This verifies existing files and
source wiring, not a new listening verdict. No audio replacement is requested.

The [review queue](review/REVIEW_QUEUE_2026-09-30.md) schedules one action at a
time. Update this ledger immediately when the author gives a verdict, including
the exact version/package and any conditions. Pending refreshed media must
never be reported as loss of a prior greenlight. Latest steering: skip already
approved actions and proceed to the next action without a confirmed individual
greenlight. The author subsequently prioritized the jog, rejected its bounce,
and accepted run round 2's slower cadence and lower carry. The optional black
beard, convex fitted helmet and collar-patch removal are approved. The author accepts the
finished look and current animations, and explicitly resumes ladder climbing
(2026-10-01); it is now the active review. Digging and
filling are accepted.

### Shield iconography — 2026-10-01

Author moves from current accepted animation work to shield variety. Chi-Rho
paint candidate now uses the author's downloaded gold sign without stretching:
`shield_icon_candidate/round2/hoplite_chi_rho.blend`,
[review](review/shield_chi_rho_round2_2026-10-01/changes.md). Original shield geometry,
UVs, boss/rim/back and approved motion remain exact; gold emblem excluded from
team tint, surrounding field team-colored. Original PNG packed unchanged.
**Gold Chi-Rho round 2 APPROVED**, author "Good work, this will do", 2026-10-01;
review/source commit `a67a16e`. Ivory round 1 superseded. Author supplies flower/border
and crescent/eight-point-star references; **both patterns APPROVED** with "excellent",
2026-10-01, review/source `e173da6`. Author then requests the tetragrammatic cross
from images4.jpg and Icon Bearer four-disc cross; these two appearances pending. Author will gather
other random patterns. Stable per-entity selection/runtime remains separate.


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

### Shield-wide cross correction / export continuation - 2026-10-01

After final acceptance, the author requested both cross patterns span the shield
face and the disks/Bs move to fit. Author: "So the disks and Bs will have to be
moved a bit to fit, then give me a preview, then return to making the sprites
game-ready". R3 supersedes only tetragrammatic_cross and four_discs_cross R2.
The gold arms now meet all four face edges. Each symbol center is equidistant
along both axes between its cross arm and the actual 48-vertex face boundary.
Original B outlines/orientation/scale and disk radius are preserved. All model
geometry, UVs, rigs, fingers, weights, other materials and source motions compare
exactly on fresh reopen. Fresh red/blue detail, body and eight native facings were
inspected and preview delivered before resuming export as instructed. This is
explicit authorization to continue; separate post-preview approval is not claimed.
Sources: shield_icon_candidate/patterns_round3/; review/shield_cross_round3_2026-10-01/.
All other look, shield and animation approvals remain in force.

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

### Live climbing correction / Round 3 review — 2026-10-02

Author confirms the Hoplite can now climb in game, but requests a leaning ladder
pose, removal of standing/climbing flicker, and upward movement within every
cycle. Author: "he has to ascend with each climb animation". Preserve previous
look, all other animation approvals, spear in the right hand and shield on back.

Native audit finds one 12-pose cycle (reversed on descent), height advanced only
at each 96-update rung boundary. Installed export removed within-cycle pelvis
rise. Round 3 rigidly tilts the equipped figure and guide 30 degrees from vertical
while retaining source rise. Original local limb/finger poses and source files
are preserved. The fixed-camera two-rung review is at
`review/ladder_lean_r3_2026-10-02/`; pending author review, not sprite-exported.
48 game-view poses plus 24 true-side poses checked: maximum deform bone length
error 0.000000119 m, saved finger quaternions unchanged. Decoded delivered GIF
phase/seam sheets visually inspected. These limited preservation checks do not
certify the source motion's anatomy or exact fit to the native ladder.

Runtime delayed-image and climb-exit presentation corrections are installed
separately, with the new voice bank and all appearance variants preserved.
Native tests pass the complete five-rung exit and delayed phase requests for
ascent/descent in all eight directions. Post-fix game flicker, exact native
ladder projection/height matching and the revised art install remain pending.

### Angled climb approved and installed — 2026-10-02

Author: "That looks right, get it in-game". Round 3 from commit `7ce88fd` is
APPROVED: 30 degrees from vertical with ascent within each cycle. This authorizes
the sprite export and installation. All previous look and animation approvals
remain in effect.

Installed `game_ready_ladder_r3`: 1,344 new climb frames across fourteen shield/
beard appearances, plus the default plain copy. Original local poses are
preserved. Packed pivots match the native rung's 30-pixel vertical movement and
facing-dependent horizontal movement at the existing 0.9 display scale.

All sixteen native ascent/descent offset cases, the full 29,540-frame / 84-track
decoded package check and runtime PreviewChecks pass. The installation changes
61 art/inventory files and preserves the current runtime continuity correction,
audio, configuration, other animations and other units. LadderMode is Enabled.
The game was not launched; exact alignment and playback on a live ladder remain
for the author's playtest. Receipt: `game_ready_ladder_r3/installation.json`.

### Live R3 accepted; horizontal centering correction installed — 2026-10-02

Author: "Much better!" The remaining issue is a constant sideways displacement,
"about the width of the ladder", with its direction changing by ladder facing.
The existing 30-degree motion and all previous approvals remain protected.

Read-only measurement finds that the R3 tilt shifts the first pelvis anchor by
21.672 screen pixels in diagonal views and 30.649 pixels in side views. R4 removes
only this added static horizontal displacement through the packed pivots, keeping
all images, vertical pivots, cycle/rung movement and local poses unchanged. Fifteen
tracks / 1,440 rows checked; full decoded package and runtime checks passed.

Installed 31 metadata/inventory files with runtime, audio, configuration and all
other art preserved. The game was not launched. Live centering remains pending
author verification; this entry records implementation, not a new approval.
Receipt: `ladder_alignment_r4/installation.json`. Matched actual-pixel proofs:
`review/ladder_alignment_r4_2026-10-02/`.

### Climb approved; ground shadow removed and installed — 2026-10-02

Author: "The ladder animation is good, the problem is the shadow, they don't
need a shadow while climbing". Preserve the current animation and alignment;
omit the ground-shadow finishing layer only from climbing sprites.

R5 uses the original approved Cycles body renders, after first matching the
previous finished crops to the installed pages. All 1,344 unique climb frames
plus the default copy are shadow-free; opaque body pixels and every frame-table
field remain identical. Full decoded package and runtime checks passed. Only
46 climb page/mask/manifest/inventory files changed, retaining all other art,
runtime, speech, configuration, movement and cycle seams.

Installed with the game closed. The game was not launched; live verification
of shadow removal remains pending. Receipt: `ladder_no_shadow_r5/installation.json`.
Matched actual-pixel proofs: `review/ladder_no_shadow_r5_2026-10-02/`.

### Arrow and forward death physics candidates — 2026-10-02

Author: "We only need the arrow and the forward melee fall. I want more natural
ragdolling"; "Do ragdoll physics if you can". These two deaths now require a new
review. Other animation/look approvals and the climbing shadow removal remain
in effect. No third clean backward performance is being developed.

R1 uses actual Blender/Bullet physics with twenty jointed body proxies and two
independent dropped equipment hulls, baked onto the existing model. Source mesh,
material, rest-bone, bone-scale and original finger data are preserved. Each saved
scene passes 449 sampled floor checks and all 24 native review poses. Generic
proxy limits are not anatomical certification; triangle-level body/equipment
clearance is not certified, and their contact response is disabled in the solver.

PENDING AUTHOR REVIEW, not approved or installed. Current 24-phase Cycles clips,
multi-angle landed comparisons and checks are in
`review/death_physics_r1_2026-10-02/`; reproducible scenes and recipes are in
`actions/death_physics_r1/`. No sprite export or runtime changes in this round.

### Flat torso and clear limbs: death R2 — 2026-10-02

Author: "Try again and stiffen the midsection, make sure he is flat on the back
or stomach without limbs rolling underneath his body". R1 is rejected for this
correction. All unrelated animation and look approvals remain protected.

R2 uses fixed spinal/clavicle joints, broad front/back torso collision surfaces,
and tighter hip/knee/shoulder limits. It preserves the original outfit, materials,
finger poses, rest skeleton and scales. Arrow lands on the back; forward melee
lands on the stomach. The separately released shield moves clear of the body.

Each saved fall is sampled 449 times, with 269 settled torso/limb landmark checks
and all 24 native output poses. Contact-window checks cover 344 forward and 337
arrow samples with no elbow/wrist/knee/ankle beneath the torso footprint. Final
torso face tilt is 0 degrees forward / about 1.21 degrees arrow; pelvis/chest
folding is zero. This test detects tucked limbs in R1; it is not continuous
triangle-level collision certification. All native poses clear the floor; the
forward continuous interpolation has at most 1.24 mm of garment penetration.

PENDING AUTHOR REVIEW; no sprite export or installation. Cycles clips, matching
R1/R2 comparisons and unobstructed diagnostic views are in
`review/death_physics_r2_2026-10-02/`; reproducible scenes and checks are in
`actions/death_physics_r2/`.


### Hoplite ranged approved; melee death redo — 2026-10-02

Author: "That's maybe a bit too rigid, but it works for the ranged death. Let's
do the melee death over". R2 arrow/ranged death is approved as reviewed in
`art/hoplite/review/death_physics_r2_2026-10-02/hoplite_back_arrow_ragdoll_r2.gif`.
Its source/state/review files stay protected. R2 melee is rejected for stiffness.
Revise only forward melee with controlled torso and shoulder give, retaining
the requested flat prone landing and limbs clear of the torso. Original outfit,
materials, skeleton, scales, fingers and unrelated animation approvals remain.
The new melee R3 requires review; no sprite export or installation this round.

R3 melee candidate: knees/hips buckle, bounded spine/clavicle/neck joints give
during impact, and a gradual late correction of the baked spine eases out the
residual waist arch. The raw Bullet simulation remains retained separately.
The corrected knee hinge lets the lower legs settle instead of amplifying the
initial bend. Original model, materials, skeleton/scales and fingers are preserved.

Fresh-reopen coverage: 449 quarter-frame samples, all 24 native poses, 331
contact-window and 269 settled landmark samples, with no checked elbow/wrist/
knee/ankle beneath the torso. Waist flex peaks at 34.04 degrees and finishes
at 3.46; final chest facing is 5.17 degrees from horizontal. Sampled body floor
clearance is at least 1.53 mm (native poses 1.74 mm). R2 ranged inputs and review
media retain their original SHA256 fingerprints. These are limited proxy/landmark
checks, not continuous mesh collision or anatomical certification.

R3 MELEE PENDING AUTHOR REVIEW. Cycles clip, matched R2/R3 landing views and
unobstructed diagnostic: `review/death_physics_r3_2026-10-02/`.
Recipe and saved-scene checks: `actions/death_physics_r3/`. No export or install.


### Hoplite melee death: knees first — 2026-10-02

Author: "maybe falling to the knees a bit first". R3 melee needs a clearer
knee-drop beat before the forward collapse. Revise only the melee onset and
dependent equipment timing, retaining soft torso motion, a flat prone landing
and limbs clear of the body. The R2 ranged death remains approved and unchanged.
Original outfit, materials, skeleton, scales, fingers and unrelated animation
approvals remain protected. New melee R4 requires review; no sprite export or
installation this round.

R4 candidate reaches both knees before the soft forward collapse. Reference-led
support lasts source frames 18–23, followed by Bullet release at 24; the knees
gradually unfold during the fall. Late art cleanup of the bake relaxes residual
waist curl/torso roll. R2 ranged remains approved and unchanged; R3 is a preserved
comparison checkpoint requiring this correction.

Fresh-reopen coverage: 449 quarter-frame samples, all 24 native poses, 21 knee-
support samples, 292 contact-window and 269 settled landmark samples. Both knee
joints stay within 9.32 cm of the floor with the head above 92.42 cm during the
support beat. No checked limb landmark beneath the torso in the contact/settled
windows; final chest facing is 4.77 degrees from horizontal. Original geometry,
materials, rest bones/scales and finger poses are preserved. These are limited
proxy/landmark checks, not continuous mesh collision or anatomical certification.

R4 MELEE PENDING AUTHOR REVIEW; no sprites or installation. Cycles clip,
matched R3/R4 knee-beat and final-landing comparisons, and equipment-hidden
diagnostics: `review/death_physics_r4_2026-10-02/`. Sources/checks:
`actions/death_physics_r4/`.


### Hoplite selected death approval and blood export — 2026-10-02

Author: "That will do, let's use that, we'll need blood pooling for both and
then get it set in-game". R4 knees-first forward/melee death is APPROVED
(source commit 271e450). R2 ranged/arrow remains APPROVED. Add blood beneath
both settled poses and export/install these two motions across all seven
shield and two beard appearances. Reuse R4 for both non-arrow native death
blocks, including Maceman/siege causes; R2 fills the arrow block. Preserve all
other appearances, actions, shadow-free climbing, audio, config and runtime.
This author request explicitly authorizes the art-only in-game installation.
Recipes and receipts: `art/hoplite/deaths_game_ready_r1/`.


### Hoplite approved deaths installed with blood — 2026-10-02

R4 knees-first melee and R2 arrow deaths INSTALLED at 15:58:09 -05:00,
all fourteen shield/beard appearances and default. Blood pools under both
settled corpses, without team tint or blood shadow. Both non-arrow native
death blocks reuse R4; arrow uses R2. Complete package / runtime checks and
mocked install / injected-failure rollback passed. 5,376 unique renders,
8,640 installed death slots; all 9,716 unrelated variant sprite crops and
pivots identical. Private actions, shadow-free climbing, audio/config/runtime
preserved. Installed previews decoded from the actual game files. Live gameplay
remains for the author; the game was not launched.
Receipt / rollback: `art/hoplite/deaths_game_ready_r1/installation.json` and
`runtime/preview/backups/20261002-155803-hoplite-deaths-ragdoll-r1`.


### Hoplite single deliberate thrust candidate — 2026-10-02

Author: "the double stab action for attacking is way too fast and looks spastic
in-game even on slower speeds"; selected "One deliberate thrust". Existing
melee approval is superseded for this correction. Build one underarm thrust
with a slower wind-up and full recovery, preserving the current look, three
attack heights, fingers, rest skeleton, scales and unrelated animation work.

R1 candidate: 1.65 seconds at normal speed, wind-up to 0.40 s, extension at
0.75 s, release at 0.85 s, recovered at 1.45 s, then guard pause. The previous
overhead/regrip and second jab are omitted. Uses installed B3 phases 1–3 and
B4 phase 4, with new continuous timing and planted legs. Those inputs are
preservation anchors; the generic human-authored reference clips beneath
them are Quaternius CC0 Punch_Cross / OverhandThrow, not a spear capture.

Fresh-reopen audit preserves 21 meshes/materials, 65 rest bones, 40 fingers,
original scales and nine existing actions. 399 half-tick pose samples and 201
triangle-contact samples: no tested spear/body, spear/shield or shield/body
cuts. Original grip/strap contacts are reported separately. Wrist/ground/loop
and timing metrics are in `actions/single_thrust_r1/audit.json`; these are
sampled contact/proxy checks, not continuous collision/anatomical certification.

R1 PENDING AUTHOR REVIEW. Cycles multi-angle clips for level/up/down:
`art/hoplite/review/single_thrust_r1_2026-10-02/`. Proposed playback only;
not native/in-game playback. Sources: `art/hoplite/actions/single_thrust_r1/`.
No sprite export, game installation, audio or runtime changes this round.
The separate exact-Hoplite timing/sound route and state 107 building attacks
remain implementation work after approval; native damage cadence is protected.


### Hoplite three stabs and deeper pullback — 2026-10-02

Author: "Have him pull back a bit more before the strike and give me a second
variant of this stab too", then "3 attack animations total". Revise R1's
chamber and supply THREE single-strike variants. R1 is not approved; all other
animation/look approvals remain protected. No export or installation yet.

R2: deeper low underarm stab (hand draws back another 14 cm), higher chamber/
thrust, and deliberate overhand stab. Low/high cycles are proposed 1.65 s;
overhand is 2.15 s, with a slower raise and controlled return. Each has level,
up and down aiming data. Original fingers, model/materials, rest bones,
scales, nine original actions, installed art/audio/runtime, climbing and deaths
remain protected. Quaternius CC0 Punch_Cross/OverhandThrow are generic human
coordination references beneath B3/B4 preservation inputs, not spear captures
or quality certification of existing AI work.

The first fixed-roll chamber failed wrist checks; old phase-6 articulation
failed forearm/cuirass checks, and local-channel interpolation caused an
overhand spear/shield sweep. Those probes remain documented. R2 uses a
bounded arm solve for the chambers and world-shaft targets with complete-arm
continuity for the overhand, followed by recovery along the solved path.

Saved-file audit: 1,317 half-tick pose samples and 663 integer-tick triangle
checks over nine aimed actions. No tested spear/body, spear/shield,
shield/body or forearm/hand-to-cuirass cuts. Wrist swing under 7.50 degrees,
ankle drift under 3.92 mm, original look/fingers/actions preserved. These
checks are sampled, not continuous collision or anatomical certification.

R2 PENDING AUTHOR REVIEW. Recipes/checks:
`art/hoplite/actions/single_thrust_r2/`; multi-angle Cycles previews and
matched pullback/arm proofs: `art/hoplite/review/single_thrust_r2_2026-10-02/`.
Private runtime timing/three-variant selection, synchronized hit sounds,
interruptions and building attacks remain work after art approval; native
damage cadence stays protected.


### Hoplite three attacks approved for native playback — 2026-10-02

Author: "Ok, we'll call that good make sure they're smooth and fast in-game to
fit the attack window." APPROVED all three R2 attacks shown in review commit
66776ece, source 65ebf399. Export/install deeper underarm, higher and overhand
single-strike motions for all fourteen shield/beard appearances. Timing may be
compressed to native windows; preserve the look and unrelated approvals.

Native melee remains four passes: low / high / low / overhand, durations
21 / 45 / 21 / 45 updates (0.525 / 1.125 seconds at 40 Hz). Full extension
must align with native counter 3. Add intermediate sprite poses driven by the
native current-minus-last clock; do not alter native state, delay, counters,
targets, damage or audio cadence. State 107 uses the low level-aim thrust in
its native 28-update pass; its building damage/sound still occur at pass end.
Recipes and installation receipts: `art/hoplite/attacks_game_ready_r2/`.

The approved source has three styles and three aims, with sampled preservation
and contact checks. Game-scale smoothness and live interrupted-action behavior
remain author QA after installation. The game is not launched by this work.


### Hoplite three single attacks installed — 2026-10-02

Author approved all three R2 stabs and requested smooth, fast native-window
playback. Installed source `ad6918e4` retains the four
native melee passes as low / high / low / overhand: 21 / 45 / 21 / 45 updates
(0.525 / 1.125 seconds at normal speed). The 32 sampled sprite poses reach full
extension at native hit counter 3 and recover to guard within the same window;
speed and pause follow the engine clock. Damage and sound banks are unchanged.

All seven shields and both beard appearances passed crop round-trip, decoded
PNG/mask, slot, pivot and inventory checks: 32,256 unique frames. The 288 exported
geometry samples passed the scoped wrist and clearance checks. The twelve native
style/aim transitions share the same exported guard pose. Complete runtime
checks and the actual installer against workspace copies passed, including an
injected post-write failure that restored original art, runtime and receipt.
The game was closed during installation and was not launched by this task;
live combat QA remains unverified.

Receipt: `art/hoplite/attacks_game_ready_r2/installation.json`. Runtime startup
marker: `Hoplite attacks ready: three single-strike styles`; first-use markers
name each style. Existing movement, shadow-free climbing, deaths, audio,
configuration and all unrelated installed files were retained. For rollback,
close the game and use `art/hoplite/attacks_game_ready_r2/rollback.ps1`; it checks
for later installation drift before restoring backup `C:\Users\danjo\source\repos\shcde-byzantine-mod\runtime\preview\backups\20261002-203741-hoplite-three-attacks-r2`.

### Hoplite recovery and double-poke revision R3 — 2026-10-02

Live author QA rejects R2 melee motion as stiff and slow, with an elbow pop and
too much time between strikes. Author suggests longer double pokes with a quick
overhead, then clarifies: "The slow recovery is what's bad yeah, and I like the
attack variety, but we need to keep it smooth." The earlier R2 melee approval is
superseded by this live correction. Appearance and all unrelated approvals stay
protected; do not reopen movement, climbing, digging, deaths, shields or audio.

R3 PENDING AUTHOR REVIEW: low and high double-poke styles plus a compact overhead.
Remove the long resting guard hold, pace the pokes through their complete arm
paths, and recover directly instead of reversing the raised overhead wind-up.
An attempted strictly descending elbow guide was discarded after visual review
because it spread the arm outward. The final overhead retains a small initial
follow-through lift (recorded in the audit), then descends without the old second
lift. That is a candidate acting choice, not an anatomical certification.

Review timing is the proposed 40-Hz, 132-update native cycle: low double 45,
overhead 21, high double 45, overhead 21. Paired-pass playback and an additional
overhead impact sound would be needed after approval; neither is implemented.
No sprite export, runtime/audio change, installation or game launch in this
revision. State 107 building attacks retain installed behavior.

Sources and saved-file checks: `art/hoplite/actions/double_thrust_r3/`. Multi-angle
Cycles clips, aimed versions and matched elbow recovery proof:
`art/hoplite/review/double_thrust_r3_2026-10-02/`. Explicit Blender action slots
and comparison to authored poses guard the preview/audit playback. Check coverage
is 675 half-tick poses and 342 integer-tick contact samples across nine actions;
original geometry/materials, fingers, rest bones, scales and 18 existing actions
are preserved. Author visual review remains the quality gate.

### Hoplite cycle accepted; overhead speed adjustment R4 — 2026-10-02

Author: "That's good, the jab overhand is a bit fast." ACCEPT R3's low/high
double-poke motion, recovery and overall variety at source `9c51df6`; retain its
geometry and choreography. Adjust only the overhead drive speed, then review it.

R4 PENDING AUTHOR REVIEW: overhead preparation remains 5 updates; drive grows
from 4 to 5 updates (25% longer), contact moves to update10, and quick recovery
takes 11 instead of 12. Overhead stays 21 updates and the complete cycle stays
132 updates / 3.3 seconds. All 27 R3 actions remain unchanged in the new scene.
The three retimed aims pass 129 half-tick pose and 66 contact samples, with the
same protected source look/fingers/rest/scales and no sampled weapon/body/shield
or selected forearm/cuirass crossings. Author acting review remains pending.

Recipe and audit: `art/hoplite/actions/overhand_pacing_r4/`. Full-cycle previews:
`art/hoplite/review/overhand_pacing_r4_2026-10-02/`. No sprite export or install;
paired-pass runtime routing and additional overhead sound remain unimplemented.

### Hoplite overhead still fast; stronger pacing adjustment R5 — 2026-10-03

Author: "Ok, the overhead jab is a bit fast still." R4's speed is not approved;
retain the approved R3 low/high double pokes and keep the overhead spatial path.
R5 increases the drive from 125 to 200 ms (5 to 8 updates), leaving preparation
at 5 and assigning the remaining 8 updates to the direct return. Contact13;
overhead21 and full cycle132 / 3.3 seconds remain unchanged.

R5 PENDING AUTHOR REVIEW, including the shortened recovery. Fresh saved-file
checks preserve all 30 R4 actions and the source geometry/materials/fingers/rest/
scales. Three aimed actions pass 129 half-tick pose and 66 integer-tick contact
samples, with no sampled weapon/body/shield or selected forearm/cuirass crossings.
Natural acting remains the author's visual judgment.

Sources: `art/hoplite/actions/overhand_pacing_r5/`. Cycles game/side previews:
`art/hoplite/review/overhand_pacing_r5_2026-10-03/`. No sprite export, runtime/audio
edit, install or game launch. Additional overhead sound remains a proposed
motif-update58 event for later implementation.

### Hoplite overhead recovery rejected; R6 slower return — 2026-10-03

Author: "Too fast still, it's the recovery on it that's too fast". This corrects
the interpretation of the speed complaint: R5 return is REJECTED. Retain its
preparation/strike and spatial path as a scoped checkpoint, without claiming
new approval of the entire overhead action. R3 approved double pokes stay intact.

R6 PENDING AUTHOR REVIEW: recovery doubles from8 to16 updates (200 to400 ms),
without a contact/guard hold. Preparation5, drive8 and contact13 are unchanged.
Overhead now29 updates / 725 ms; complete review cycle148 updates / 3.7 sec.
The longer choreography does not fit the previously proposed132-update route
unchanged. Resolve cadence/contact integration separately before export/install;
do not shorten the reviewed recovery silently or retime native damage by default.

Fresh saved-file audit preserves all33 R5 actions, geometry/materials/fingers/
rest/scales. Across three aims,177 half-tick poses and90 integer-tick contact
checks pass, including correspondence to the original R5 path at half recovery
speed. Selected arm regions are nonempty. No sampled spear/body/shield or selected
forearm/cuirass crossings; numerical samples are not an acting certification.

Recipe: `art/hoplite/actions/overhand_pacing_r6/`. Review:
`art/hoplite/review/overhand_pacing_r6_2026-10-03/`, including matched R5/R6
elapsed-time recovery proof and Cycles game/side clips. No sprite export,
runtime/audio edit, install or game launch. R6 author verdict remains pending.

### Hoplite R6 overhead recovery approved — 2026-10-03

Author: "Great, this works". APPROVED the displayed R6 level-aim combat cycle
from source `5107489`, including the overhead's 200 ms strike and 400 ms direct
recovery with no added hold. Retain the approved R3 low/high double pokes at
`9c51df6`. This verdict supersedes R6's pending motion status and R5's rejected
fast return; preserve the reviewed preparation, strike, recovery and transitions.

The up/down aims use the same R6 timing and passed the recorded sampled audit;
they were not separately displayed in this approval turn. Do not describe their
individual acting as separately reviewed. Approval receipt:
`art/hoplite/actions/overhand_pacing_r6/approval.json`, identifying the exact
scene and reviewed GIF hashes.

The approved review cycle is148 updates / 3.7 sec. Native cadence/contact mapping
remains unresolved, so this is motion approval, not installation or live QA.
Keep the 400 ms recovery when integrating it; do not silently shorten it to fit
the earlier132-update route. No runtime, audio, sprite export or installed file
change occurs in this approval-recording turn.

### Hoplite approved combat installed for live review — 2026-10-03

Author requested: "Well get it in-game ready so I can verify I like it".
INSTALLED at02:37:09 CDT, with the game closed. Approved R3 low/high double
pokes and R6 overhead are exported across all three aims, eight directions,
seven shields and both beard appearances:32,256 unique new sprites, plus the
plain-clean default copy. The400 ms overhead recovery remains intact.

The exact-Hoplite single-player route extends the native cycle from132 to148
updates /3.7 seconds. Native damage amounts/formulas and counter3 contacts remain;
repeated damage opportunities are about10.8% less frequent. Cosmetic overhead
contacts use the existing shuffled spear bank and add no damage. Building attacks
retain the previous atlas. Config, voices/banks, movement, climb, deaths and all
unrelated installed files were verified unchanged.

Coverage:288 actual exported pose samples,12 guard transitions, pinned native
function/tables, all148 clock ticks/aims/facings and a separate terminal-counter
model passed. All sprites/masks decoded, every new packed crop round-tripped,
the fourteen-appearance atlas sample was visually inspected, and the complete
candidate runtime/package checks passed. A workspace-copy installer test proved
successful installation and restoration after an injected post-copy failure.
The actual install verified588 preview files and1474 other plugin/config files.

Receipt: `art/hoplite/combat_game_ready_r6/installation.json`; validation/source
recipes and rollback are in the same folder. Backup:
`runtime/preview/backups/20261003-023658-hoplite-combat-r6/`.
Candidate DLL SHA256: `5B8DCCD35EC9CC65A0C46CF9BF34CC8B91E490F610DF07925E707760F9FBCD84`.
LIVE AUTHOR REVIEW PENDING: the game was not launched, and native-hook behavior,
interrupted combat and in-game acting are not certified by these offline checks.

### Hoplite live approval; speed and size correction — 2026-10-03

Author: "Everything looks good" approves the installed R3 double pokes/R6 overhead after live review. Preserve those animations and the existing shield/beard appearances. New direction: movement should match the live stock Spearman, replacing the alternating3/2 walking schedule. Enlarge ordinary Hoplite sprites by10% relative to the installed90% display scale (new99% scale). Author exception: "On the ladder I noticed they must be smaller, so leave that one the same". Preserve the private ladder track's original size, pixels, pivots and timing. Apply display enlargement through pixels-per-unit metadata; no model, image or motion edits. Speed/size live verdict pending the new installation.

### Hoplite Spearman speed and size installed — 2026-10-03

INSTALLED at11:14:45 CDT for author live review. Exact Hoplites use the live Spearman base movement delay in ordinary, pursuit and formation walking states101/105/122. The engine retains the active/pending wait and recalculates native terrain and formation limits; run/pause modifiers and movement-based walk/run playback stay intact. Stock units, unknown speed overrides, multiplayer and ladder/combat/dig/fill/death action states are not written by the movement route. Static measurement confirms Spearman ID24 delay1 and Pikeman ID25 delay2; native type tables are unchanged.

Display size is10% larger relative to the previous90% scale, now99%, across105 non-ladder tracks for all fourteen appearances and the default copy. All60 ladder-track files retain their exact prior size and hashes. PNG pixels, sprite rectangles, normalized pivots and approved animation/combat timing remain unchanged. The separately installed spear-audio R4 Preview DLL is retained byte-identical.

Release build, native table/enum checks, actual movement runtime against a simulated engine (including pursuit/formation, action isolation, pending/load waits, terrain/formation/run modifiers, multiplayer and gait/stall), complete sprite package checks and injected post-copy rollback test passed. The scoped install verified actual game files and saved a rollback backup. No game launch by the agent. Live speed/size approval remains pending the author's restart; the previously installed combat is approved by "Everything looks good".

Recipe, validation, installation receipt and rollback: `art/hoplite/speed_scale_r1/`. Size comparison: `art/hoplite/review/speed_scale_r1_2026-10-03/size_comparison.png`. Backup: `runtime/preview/backups/20261003-111435-hoplite-speed-scale-r1/`. Movement DLL SHA256: `52242C82FF60E97798A50F86EF0DB0F5FDBE7FD4374D6F43F1050A5658349717`.

### Dig/fill knee and back-shield review reopened — 2026-10-03

Author reports a noticeable backward left knee and a poorly fixed back shield
in installed digging, and requests dig-animation review. Earlier dig/fill
acceptance does not close these new defects. Author also directs that motions
must be reusable across the human characters. Preserve unrelated accepted
combat, look, movement/size, climbing, deaths and audio.

R1 REVIEW CANDIDATE: `actions/dig_back_fix_r1/dig.json` corrects only the left
leg's bend plane while retaining its ankle transform and the B4 arms/torso/right
leg/grips/tool/clod paths and timing. The shield now uses one fixed torso socket
throughout the cycle. Complete native15-phase dig and reversed fill previews,
matched before/after and rear attachment view are under
`review/dig_back_fix_r1_2026-10-03/`. Existing atlas Cycles appearance, team tint,
fixed-color shield art and prior shovel/soil brightness polish are retained.

Fresh saved-scene checks cover375 body and135 prop matrices,15 native phases,
21 source meshes/UV/weights,65 rest bones and9 retained original actions. The
known B4 backward-knee fixture fails the new direction test; the candidate
passes. Fixed shield placement has zero sampled body/helmet/shovel crossings;
continuous contacts and general anatomical quality are not certified. All15
rendered phases were inspected in game/side/rear views; GIF pixels/crops/native
1.5second durations checked. Author verdict remains PENDING. No sprite export,
runtime change, installation or game launch.

Shared source index/commands: `art/shared_motions/HUMAN_MOTION_HANDOFF.md` and
`art/shared_motions/catalog.json`. Exact B4 installed dig, corrected R1 candidate
and unchanged B3 cheer are explicitly distinguished from obsolete B3 dig and
Vanguard R33/R70/R71 drafts. Reusable banks freeze body/rest/evaluated matrices
and separate prop tracks. Both R1 dig and B3 cheer passed sampled exact body
transfers to isolated R69 Vanguard scenes; unit-specific equipment/cloth fitting
and equipped Vanguard review remain separate. Production control rigs and
accepted attacks were not changed by these disposable FK adaptations.

### Dig shield back fit R2 — 2026-10-03

Author: "The shield is floating over his back." R1 shield placement is REJECTED;
its knee/body correction remains a checkpoint, without a new author approval.
R2 refits the existing shield against actual posed cuirass surfaces with one
constant spine_03 mount. Central proxy bearing clearance averages203.06mm in
R1 versus39.68mm in R2, maximum56.49mm; this measures sampled proxies, not a
uniform whole-board skin gap. Zero shield/body/helmet/shovel triangle crossings
at15 native poses. Body, fingers, tools, soil and timing are unchanged from R1.

Fresh saved-scene checks passed375 body and135 prop matrices;21 original meshes,
65 original rest bones and9 original actions retained. All15 poses inspected in
game/side/rear views, with full dig/fill loops and matched R1/R2 comparison.
Review: `review/dig_back_fix_r2_2026-10-03/`. Shared catalog now points to
`art/shared_motions/banks/dig_r2.json`; reusable body matrices equal R1 exactly.
R2 author verdict PENDING. No sprite export, installation or game launch.

### Dig/fill arm and shovel grip R3 — 2026-10-03

Author: "His arm placement is off, it's sinking into his chest and too far up
the shovel." Reopen R2 arm/grip fitting. Preserve its shield mount and R1 knee
as scoped checkpoints, without inferring new author approval. R3 moves palms
from14cm/42cm to28cm/50cm along the handle from its top, fitting the whole arm
chains and tool together. Merely lowering hands with the old shaft failed reach
and wrist tests. The toss/recovery is lower and clears the existing shield.

Independent actual evaluated distal arm/hand/finger/sleeve selections contain
2966 left/2990 right faces. R2 has4277 sampled chest triangle pairs; R3 has0
across15 poses, and0 shield/body/helmet/shovel pairs. Original upperarm shoulder
seams are excluded; no continuous collision or anatomical certification implied.
Fresh saved-scene checks passed375 body/135 prop matrices and30 actual palm
stations (max0.008705mm error), wrist channel max23.434degrees,21 source meshes,
65 rest bones,9 original actions; knee stays forward. Core/legs, shield, fingers,
native timing/visibility and source outfit preserved. Free soil retains original
relative flight/scatter/timing with a coordinated launch translation.

All15 phases inspected in game/side/front/rear sheets, including toss/recovery;
all full/reversed GIF pixels,1.5second native timing and alpha bounds checked.
Review: `review/dig_grip_r3_2026-10-03/`. Shared current bank:
`art/shared_motions/banks/dig_r3.json`. Fresh375-matrix Vanguard FK copy transfer
passes (max0.000247mm, reported angular error0); source/production rig unchanged.
That body test does not approve equipped Vanguard fitting. R3 author verdict
PENDING. No sprite export, installation, runtime changes or game launch.

### Dig/fill right wrist/forearm R4 � 2026-10-03

Author: "You're breaking his right hand wrist, it's flipping upside down."
R3 is REJECTED for this defect. Its local bend-only pass did not measure the
whole forearm's axial turn. Independent evaluation finds R3 maximum94.678degrees
of forearm roll; full relative hand/wrist rotation stayed below22.883degrees,
so no measured180degree hand-channel flip is claimed. R4 reduces forearm roll
to69.919degrees, with full right wrist maximum24.770degrees, keeping palms at
28cm/50cm. Whole arm chains and shaft fit together; core/legs/knee, shield mount,
fingers, appearance source and native15�100ms timing/visibility are protected.

All15 matched front/side close-ups and full game/side/front/rear sheets opened,
including toss/recovery and loop join. Maximum sampled hand step falls from
57.043 to47.802degrees. Actual distal arm/sleeve chest crossings0; shield/body/
helmet/shovel crossings0. These sampled comparisons are not a natural-motion
or continuous-collision certificate. Fresh saved scene375body/135prop matrices,
30palms,21meshes,65rest bones and9original actions checked. The new known-fixture
forearm test rejects R3, unlike the prior wrist-bend-only check.

Review: `review/dig_wrist_r4_2026-10-03/`; equipped scene under
`actions/dig_wrist_r4/out/hoplite_dig_wrist_r4.blend`. Reusable current bank:
`art/shared_motions/banks/dig_r4.json`. Exact375-sample Vanguard body transfer
passed in a disposable FK scene; equipped receiving-model review remains separate.
R4 author verdict PENDING. No sprite export, installation, runtime change or game launch.

### 2026-10-05 Hoplite dig R17 start pose and sleeve join R1

Author on R16: "He has a gap between the sleeves and the arms. The model needs to be repaired. The right arm's elbow needs to point up higher, the left arms elbow is pointing in toward the chest too much. The hand's grip is correctly oriented on the shovel for both hands, but the body, arms, and stance will need tweaking". Sleeve join R1 extends each padded forearm sleeve under the tunic sleeve (open coverage rays 129/148 -> 0/0 in the R16 pose, 0/0 in R17). R17 keeps both grasps exactly relative to the shovel and refits body/clavicles/neck/legs/shovel placement: right elbow 12.7 -> 2.4 cm below the shoulder, left elbow from 5.6 cm inside to 0.5 cm outside the shoulder line, lean 42.6 -> 46.6 deg. All guards pass on the reopened file. PROPOSED: no author verdict, motion, sprites or installation; sleeve join applied to the dig branch only. See actions/dig_r17/README.md and sleeve_join_r1/README.md.

### 2026-10-05 Hoplite sleeve join as a model repair; dig R18 shove and lift

Author on R17: "The sleeve repair should be a model repair. I don't want a gap. ... I need his feet arranged so that the right foot is back, he must bend his knees and torso to dig", then "lean forward and bend knees, shove the shovel in and lift up the mud". Sleeve join R1 now repairs the master model (sleeve_join_r1/model/hoplite_sleeve_join.blend from buckle_metal) and the six installed pattern scenes (identical sleeve prints) plus the dig branch: master sweep of 626 arm poses and stored actions, open rays 129,683 -> 0. R18 (actions/dig_r18) authors game phases 2-13: right foot 52 cm back, knees 58/71 deg, lean 52.5 deg; blade driven 12.5 cm into the ground with the back heel lifting, then pried and lifted with the mud to 33 cm. 45 samples pass every guard incl. joint speed; grasps locked. PROPOSED: no author verdict, throw/recover not authored, no sprites or installation.

### 2026-10-05 Hoplite dig R19: blade beside the inside of the left foot

Author on R18: "The spot where he's digging is a bit odd, have him shoving the shovel into the ground next to his left foot on the inside of his stance", "You'll have to adjust the animation to fit". R19 (actions/dig_r19): blade enters 18 cm ahead of and 19.5 cm inside the left ankle, >= 2 cm clear of both boots every sample, 10 cm deep; lift only 6 cm by phase 13 (legs-only, guard joint-speed limit; left forearm has no twist room for an arm lift). 45 samples pass all guards. PROPOSED; lift options raised with the author.

### 2026-10-07 Hoplite dig R20: primed pose approved, stroke v1 rejected; hand-off to Codex

Primed key pose v14 (actions/dig_r20/key_primed_v14.json, tag hoplite-dig-primed-v14, evidence review/dig_primed_r20_v14_2026-10-07/): author, 2026-10-07: "We've got a great starting position". **APPROVED as the dig starting position** (3D key pose only; no motion, sprites or installation). Stroke v1 (actions/dig_r20/stroke_v1.json: shove in, pry, lift soil, back): author, 2026-10-07: "We're not going to use this animation, it's not good." **REJECTED.** Installed game dig/fill remains B4. Hand-off: CODEX_HANDOFF_2026-10-07.md.

2026-10-10 Hoplite R49 EQUIPPED 3D APPROVED: Author: "It's good, did we ever wire things up proper in-game". Exact R48 scene dc99fcbd9d86e9742105bed87273f6b251dc0d81a09eb0a48fd072633d0519c0 reviewed in commit597c724cc7a7d5a79e25358dba3ca81268be6c76. Approved R47 motion and Hoplite back shield; no ground/spear. Approval/audit: review/back_shield_r49/approval_20261010/AUTHOR_APPROVAL.json. Actual game dig still older B4; new sprite export/install/live acceptance pending. No approval of other-unit equipment.

2026-10-10 Hoplite R50 INSTALLED / GAMEPLAY PENDING: 2026-10-10 R50 installed ByzantinePreview0.1.9: exact approved R47/R49 motion, 60 native poses x8 facings with forward digging/reverse filling in the existing60-update work window; six smooth shield patterns with clean/black beards, brighter cream-gold/white motifs and no plain spawns; sleeve joins across affected actions. Normal scale0.99; ladder0.90, existing alignment and no shadow. Whole-install ABI and23840 actual production-method checks pass; art/hoplite/game_ready_r50/install_receipt.json. Other-unit files and behavior preserved. Author in-game acceptance pending.
2026-10-11 Hoplite shield live acceptance REOPENED: 2026-10-11 author rejects shield appearance: "The shields are not right. Let's review the shields again. R51 reopens shield review; all545 installed R50 hashes and six frozen source scenes match. Six-design source close-ups, installed red/blue/yellow and eight alert facings in art/hoplite/review/shields_r51/README.md. Specific correction pending; prior source approvals and R50 receipt retained; no game/art changes.
2026-10-11 Hoplite R52 gold SOURCE REVIEW PENDING: 2026-10-11 author specifies white flower/crescent and Sentinel-comparable gold on Chi-Rho, crosses/Bs/discs and compass edge ornament. R52 isolated source candidate replaces #fff0bd with Sentinel R63 #f1be6a. Four saved/reopened material-only checks and yellow/blue/red Sentinel/Hoplite source comparisons complete; art/hoplite/review/shield_gold_r52/README.md. Author preview verdict, export and install pending; existing game and Sentinel untouched.
