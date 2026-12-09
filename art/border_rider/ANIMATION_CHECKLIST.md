# Border Rider animation checklist

Updated 2026-10-07. Both complete shooting banks and subsequent cape rounds are
recorded in the live tracker below. Current art gate: target-height lance attacks;
R119 was rejected as too low for medium; raised near-level R120 is 3D-APPROVED.
Neither is installed. High-target R121 is next for author review.
Preserve approved R117/R118/R120.
The full R80–R87 riding bank was accepted: “Good, next! All 8 look good!”

This is the live review index. Older round READMEs describe their generation-time
status and can still say pending after later feedback. `CURRENT_ART.json` and
the scoped approval entries identify accepted checkpoints. A numerical pass or
an older installed atlas does not mean this newer assembly is game-ready.

## Bow equipment correction R122 (2026-10-07)

**PROPOSED:** [Mameluke-style cased bow review](review/bow_case_r122/README.md).
All seven current spear-out scenes now have a horse/saddle mount; the bow no
longer follows the moving rider's left hand. Four thrusts and the lance salute
have zero new bow/case surface crossings over their complete integer-frame
cycles. Both death endings are grounded and clear; transient collapse contacts
remain disclosed. Original body/horse/shield/cape motion is exact through 657
saved samples. This equipment review supersedes only the bow carriage in the
action rows below; their recorded motion approvals remain unchanged. No export
or install. If the older code-built R40 is retained, apply this same cased-bow
rule before treating it as a final render input.

## Road to in-game (live tracker)

**Handed to Sol/Codex 2026-10-07:** [CODEX_HANDOFF_2026-10-07.md](CODEX_HANDOFF_2026-10-07.md).
Author note, verbatim: "Make note we need a more middle stab attack that will work for
Low, Then we'll need high and middle".

**Not ready for in-game yet.** Every action below now has the cape + round shield
(2026-10-06). Remaining, in order: author verdicts on the last ones sent, then the
eight-facing sprite export, then install for the author's in-game test. One command builds each cape action:
`candidates/shared_mount/run_cape_action.ps1` (details in each review README).

| Action | Cape + round shield | Author |
| --- | --- | --- |
| Riding shot, forward | [R92](review/mantle_round_r92/README.md) | Approved: "Great! I like it." |
| Standing shot, forward | [R94](review/standing_cape_r94/README.md) | Approved: "The video looks good." |
| Riding shot, front-right | [R95](review/cape_front_right_r95/README.md) | Approved: "That's good" |
| Riding shot, right | [R96](review/cape_right_r96/README.md) | Approved: "Excellent! Next?" (batch of four) |
| Riding shot, rear-right | [R97](review/cape_rear_right_r97/README.md) | Approved: "Excellent! Next?" (batch of four) |
| Riding shot, rear | [R98](review/cape_rear_r98/README.md) | Approved: "Excellent! Next?" (batch of four) |
| Riding shot, rear-left | [R99](review/cape_rear_left_r99/README.md) | Approved: "Excellent! Next?" (batch of four) |
| Riding shot, left | [R100](review/cape_left_r100/README.md) | Approved: "Excellent! next?" (after left, front-left riding and front-right standing) |
| Riding shot, front-left | [R101](review/cape_front_left_r101/README.md) | Approved: "Excellent! next?" (after left, front-left riding and front-right standing) |
| Standing shot, front-right | [R102](review/stand_front_right_r102/README.md) | Approved: "Excellent! next?" (after left, front-left riding and front-right standing) |
| Standing shot, right | [R103](review/stand_right_r103/README.md) | Approved: "Excellent. Next?" (after right to left standing) |
| Standing shot, rear-right | [R104](review/stand_rear_right_r104/README.md) | Approved: "Excellent. Next?" (after right to left standing) |
| Standing shot, rear | [R105](review/stand_rear_r105/README.md) | Approved: "Excellent. Next?" (after right to left standing) |
| Standing shot, rear-left | [R106](review/stand_rear_left_r106/README.md) | Approved: "Excellent. Next?" (after right to left standing) |
| Standing shot, left | [R107](review/stand_left_r107/README.md) | Approved: "Excellent. Next?" (after right to left standing) |
| Standing shot, front-left | [R108](review/stand_front_left_r108/README.md) | Sent for review |
| Relaxed idle / fidget | [R111](review/cape_idle_r111/README.md) | Approved: "Excellent!" (with the idle, cheer and deaths; melee held for a six-angle look) |
| Attentive / selected stance | [R110](review/cape_stance_r110/README.md) | Approved: "Excellent! What's next?" |
| Riding / gallop movement | [R109](review/cape_gallop_r109/README.md) | Approved: "Excellent! What's next?" |
| Upper lance attack | R40 (separate two-thrust action; no cape yet, old shield) | Not yet shown with the cape |
| Low lance thrust | [R117](review/jab_shoulders_r117/README.md) (deeper recoil, shoulder turn; cape in cape_jab_r117) | Approved: "Great!" (2026-10-07) (asked on R113: "recoil the weapon back more and turn his shoulders out and in") |
| Underhand downward stab (new) | [R118](review/underhand_stab_r118/README.md) (cape in cape_stab_r118) | Approved: "Great!" (2026-10-07) (requested: "holds the spear underhand and stabs down") |
| Middle/low-target thrust | [R119](review/middle_low_stab_r119/README.md), [cape review](review/cape_middle_r119/README.md) | Rejected for medium: "That's too low for a medium attack"; retained as an unapproved low candidate |
| Level medium thrust correction | [R120](review/medium_stab_r120/README.md), [cape review](review/cape_medium_r120/README.md) | 3D-APPROVED: "Perfect! Next?" on e100407f (2026-10-07); no export/install |
| High-target thrust | [R121](review/high_stab_r121/README.md), [cape review](review/cape_high_r121/README.md) | PROPOSED; 13-14 degrees upward, complete recovery, native arm bounds/original fist preserved; author review pending |
| Victory / cheer | [R112](review/cape_cheer_r112/README.md) | Approved: "Excellent!" (with the idle, cheer and deaths; melee held for a six-angle look) |
| Ordinary death + corpse | [R114](review/cape_death_r114/README.md) | Approved: "Excellent!" (with the idle, cheer and deaths; melee held for a six-angle look) |
| Arrow death + corpse | [R115](review/cape_arrow_death_r115/README.md) | Approved: "Excellent!" (with the idle, cheer and deaths; melee held for a six-angle look) |
| Eight-facing sprite export (layers, team colour, shadows) | not started | |
| Install + in-game test | not started | |

## Why recent previews look similar

R80 onward reuse one complete draw, release and recovery. Each new round changes
where the rider shoots **relative to the horse**, whose facing stays fixed in
these close previews. These are direction variants of one action, not different
attacks. Turning the whole model/camera to eight views is a separate export step.

## Riding bow shot — eight relative aims

| Relative aim | Angle | Current review | Author verdict | Exported/installed |
| --- | ---: | --- | --- | --- |
| Forward | 0° | [R80](review/riding_shot_r80/README.md) | Accepted: “Looking good, next” | No |
| Front-right | −45° | [R81](review/riding_diagonal_r81/README.md) | Accepted: “good, next” | No |
| Right | −90° | [R82](review/riding_right_r82/README.md) | Accepted: “Excellent, next!” | No |
| Rear-right | −135° | [R83](review/riding_rear_right_r83/README.md) | Accepted: “Good! Next!” | No |
| Rear, turning through left | 180° | [R84](review/riding_rear_r84/README.md) | Accepted: “Excellent! Next” | No |
| Rear-left | +135° | [R85](review/riding_rear_left_r85/README.md) | Accepted: “Good, next!” | No |
| Left | +90° | [R86](review/riding_left_r86/README.md) | Accepted: “That's good, next!” | No |
| Front-left | +45° | [R87](review/riding_front_left_r87/README.md) | Accepted: “All 8 look good!” | No |

**All eight riding aims and their combined overview are approved.** Preserve this
bank; do not restart individual riding-direction reviews. The [labelled eight-aim moving overview](review/riding_front_left_r87/eight_riding_aims.mp4)
and [full-draw comparison](review/riding_front_left_r87/eight_riding_aims_full_draw.jpg)
are accepted. Their generation-time labels/receipts still say R87 pending;
the subsequent scoped approval in CURRENT_ART supersedes that label.

## Distinct action families

| Needed action | Existing work / authority | Current closure status |
| --- | --- | --- |
| Relaxed mounted idle / fidget | [R28](candidates/shared_mount/REST_FIDGET_R28.md); later shared-mount README records author's acceptance | Motion accepted earlier; final shield/mantle assembly and all facings still need checking |
| Attentive / selected stance | [R34](candidates/shared_mount/UPRIGHT_SELECTED_R34.md) | Upright **static pose** exists; selection-aware routing and final equipped review pending. Do not claim a second animated native idle |
| Riding / gallop | [R35](candidates/shared_mount/MOVEMENT_R35.md); moving horse/seat also checked throughout R80 onward | Full-horse preview exists; final independent facing/layer/cadence review pending |
| Slower movement | R35 gait and [carrier audit](ANIMATION_COMPLETION_AUDIT.md) | Verify native slower-speed playback. A dedicated walk is not an independent native carrier block |
| Stationary bow shot, all eight relative aims | [R88 complete bank](review/stationary_bank_r88/README.md); preserves accepted R80–R87 upper actions and R79 rear turn | Complete shown bank accepted 2026-10-05: “All good, what else?”; other horse facings, mantle, layers and game timing remain separate |
| Bow shot while riding, all eight relative aims | R80–R87 table above | All eight and combined overview approved; retain these motions |
| First / upper lance attack | [R40](review/melee_free_reins_r40/README.md), [R48 all-side preview](review/all_sides_r48/README.md) | Draft/all-side review exists; final current shield/mantle and combined native cycle pending |
| Second / low lance thrust | [R47](review/straight_jab_r47/README.md), [R48 all-side preview](review/all_sides_r48/README.md) | Corrected full-action draft/all-side review exists; formal closure of current assembly pending. Rejected R41–R43/R45 probes are not approved substitutes |
| Building attack | Carrier reuses melee | Include in combined melee-cycle routing/checks; no separate invented clip needed |
| Victory / cheer | [R53](review/victory_head_r53/README.md), CURRENT_ART.victory | Shown motion accepted; custom game routing and eight-facing export pending |
| Ordinary death + held corpse | [R56](review/death_spear_settle_r56/README.md), CURRENT_ART.ordinary_death | Shown motion/grounded spear accepted; native retiming, layer/hold and all-facing checks pending |
| Arrow death + held corpse | [R56](review/arrow_size_spear_settle_r56/README.md), CURRENT_ART.arrow_death | Shown arrows, fall, spear settling and blood pools accepted; native layer/hold/export checks pending |

The source audit finds **no separate native ladder, digging, flinch or high/low
shooting block** for the Horse Archer carrier. Mounted ladder/dig animations
are not missing Border Rider work. A separate jog is also not a native block.
Custom selected stance and victory need explicit routing rather than presumed
native slots. See the [carrier audit](ANIMATION_COMPLETION_AUDIT.md).

## Remaining completion gates

- [x] Finish author review of all eight relative riding-shot aims.
- [x] Prepare a labelled eight-aim moving overview from verified native frames.
      Combined author playback review accepted: “All 8 look good!”
- [x] Prepare both combined corrected stationary/moving aim banks, clearly labelled.
      Moving bank is approved; [R88 stationary bank](review/stationary_bank_r88/stationary_eight_aims.mp4)
      is approved. All 968 equipped samples and 1008
      native frames verify; complete phase banks and critical side/game proofs inspected.
- [x] Author approval of the complete R88 stationary-bank playback, 2026-10-05:
      “All good, what else?” Preserve this bank and the approved riding bank.
- [ ] Carry current shield fitting through idle, attentive posture, riding,
      both spear attacks, victory and deaths; preserve earlier accepted motion.
- [ ] Finish waist-length mantle fit and real animation cloth caches, including
      tack/sling/armor clearance. [R89](review/mantle_motion_r89/README.md) now has
      real six-cycle cloth and an explicit 3D loop fit on one forward riding shot;
      collar/shoulder intersections and preservation audit remain unresolved.
      Author approval, standing cape and all other action coverage are pending.
- [ ] Combine the two chosen lance attacks into the native melee loop, with
      actual hit events at native phases 8/17 and complete recovery/loop closure.
- [ ] Check bow↔spear, idle↔ride, shot↔idle/ride and death-from-action transitions.
- [ ] Check eight horse facings × eight relative shot aims for each standing and
      moving bank, at independent gait/shot offsets, with correct two-layer
      occlusion/pivots. This is export coverage, not 64 new unique performances.
- [ ] Carry six horse coats, independent shield patterns, team color and shadow
      through the final accepted assembly; check representative combinations.
- [ ] Bind preview shot/recovery/release timing to native tables/events and verify
      actual game cadence, slower-speed cases, corpse hold/fade and blood pools.
- [ ] Export/repack the **new accepted** assembly and run private-unit/layer checks;
      preserve ordinary Horse Archers and other stock units.
- [ ] Stage/install with a receipt when allowed; then author in-game QA.

No newer R80–R87 riding-shot preview has been exported or installed. The older
2026-09-26 slot-complete staged package is a separate baseline, not completion
of this checklist. Sound/stats/recruitment/editor work is outside this animation
index and remains tracked in the runtime records.

## Stopped for Claude hand-off — 2026-10-05

[Claude hand-off](CLAUDE_HANDOFF_2026-10-05.md) records current scenes/previews,
reproduction limits, rejected trials and next steps. R89 cape and R90 alternate
teardrop are unapproved drafts; no new sprite export, staging or installation.
R90 passes 64 representative stationary-aim samples; it does not close the all-action
shield gate. R89 loop has 148 peak armor crossing pairs; fresh-file material audit
and clean refactored rebuild remain pending. Existing approved banks are preserved.

**Update 2026-10-05 (Claude):** R89b fresh-file audits pass (raw and loop). The
teardrop is **rejected** by the author: "I changed my mind on that shield, keep him
with a round shield. This one clips too much." (R90 and the R91 larger sizes are
history only.) The R89 cape was baked with the teardrop, so it is re-run on the
round shield next.
Done as **R92** ([README](review/mantle_round_r92/README.md)): clean capture path
exercised, loop peak armour crossings 66 (R89: 148), shield/arms/horse/spear/quiver 0.
**Author approved the look, 2026-10-05: "Great! I like it."** Next: collar/shoulder
clearance and armour crossings on this shot, then the standing cape.
R93 clearance trials ([README](review/collar_clearance_r93/README.md)): three collider
changes all made the crossings worse; R92 stays the current cape. Next: standing cape.
**R94 standing cape** ([README](review/standing_cape_r94/README.md)): forward stationary
shot, loop armour peak 75, other contacts 0; author review pending.


## R123 deeper windup correction (2026-10-07)

The author accepted the shown R122 bow-case fit with Excellent! Next?, then requested a deeper draw behind the waist with shoulder rotation on ALL spear attacks. Existing attack approvals remain historical; no frozen export yet. R123 was REJECTED and withdrawn by the author. Pre-R123 thrusts with the R122 cased bow are current again; deeper pullback remains unresolved. The outward sweep and separate alignment phase introduced by R123 must not become the accepted procedure. Preserve original fists and realistic full-arm/shoulder motion. Empty-case bow-action assembly and new death-case review remain separate.

Author verdict: That is wrong, undo that change. Go back and reread the instructions. See review/deep_windup_r123/rejection.json for exact words and restored input hashes.


## R124 straight rearward preparation (2026-10-07)

PROPOSED: complete medium loop, deeper hand draw and modest shoulder turn; shaft remains forward throughout. Original fist/native guards, horse and R122 cased bow retained. Review `review/rear_draw_r124/README.md` and the before/after and three-angle videos. Fresh 97 native poses, model/material and 61 cased-bow checks; cape/armor residuals disclosed. Author approval pending; low/downward/high windups queued. Original four R122 SHA-256 inputs verified unchanged and retained as baseline. R123 remains rejected. No export/install.


## R127 complete deeper draw candidate (2026-10-07)

PROPOSED: author preferred R124 to the failed R126 reach trial and requested
continued work. R127 is a complete 2.5-second medium loop, with 9.55 cm additional
rear draw over R124 and 79.59 cm forward stroke. The proposed additional 30 cm
marker remains unmet; do not close the deeper-draw item. Fresh 121 native samples
preserve fists, original guards, 50 meshes/65 shaders and connected hip/leg
sockets. Seated origin fixed; attached legs shift at most 2.21 mm. Shield and
R122 horse-mounted case retained; fresh cape and final equipped checks accompany
the complete three-angle video and labelled R124 comparison. Review
`review/shoulder_draw_r127/README.md` and `review_manifest.json`. Author approval,
other attack heights, transitions, export and installation remain pending.


## R128 high/low follow-up and medium approval (2026-10-07)

Author: "That's good enough, let's see high and low now". R127 medium is
3D-APPROVED at its actual 9.55 cm added draw; the earlier 30 cm marker is
superseded. Its source action and equipped scene are unchanged.

R128 complete high/low three-camera previews are ready. Each runs for 3 seconds
with full preparation/delivery/recovery, native anatomy/grip/contact checks,
protected body/model/material checks, fresh cape and cased-bow audits, and static
whole-cycle self-review. Cape armor residuals remain disclosed. The semantic
height fixture revision is explicit in the incident; anatomical guard limits
are unchanged. See review/height_draw_r128/README.md and review_manifest.json.

U-BOR-02 stays open: high/low author verdict, required transitions/facings/variants,
sprite export, installation and live acceptance are pending. No runtime changes.


## R129 one-second attack timing (2026-10-07)

Author: "Make them faster, this should take closer 1 second or less for an attack". Medium/high/low complete cycles now1.00second, with all preparation/recovery retained. Exact source poses/curves/model/materials are preserved after save/reopen; independent19phase evaluated bone and visible-mesh checks pass. Complete three-camera videos retain every native frame and fully decode. Existing cape cache is retimed, not fresh fast physics; original armor residuals and old700deg/s diagnostic exceeded by authorized timing are explicitly disclosed. See review/attack_timing_r129/README.md. R127 medium pose approval remains valid. R128 slow timing is superseded; new timing and high/low verdict, transitions/facings/variants, export, installation and live acceptance remain pending. U-BOR-02 stays open.


## R130 target-facing head correction (2026-10-07)

Author: "He's headbanging, can you keep his head looking at the target while he does it. The speed is looking better". R129 timing is favored but its head motion needs correction. R130 keeps all three complete attacks at one second and adds only native neck/head target tracking, transferred into the actual equipped head-skin captures. 121 reopened native phases reproduce the old roughly 49–58 degree gaze deviation and reduce it below 0.8 degrees. Non-head bones/curves, actual palms/fingers, geometry/materials and all other equipped visible vertices are preserved. Complete side/quarter/head-close videos decode; six-phase whole-cycle sheets inspected. Cape cache retained, not re-simulated; inherited armor residuals remain. Source medium body-pose approval persists, corrected head/timing/high-low author verdict remains pending. U-BOR-02 open; no sprite export or install. See review/head_target_r130/README.md and review_manifest.json.


## R130 author approval and next gate (2026-10-07)

Author: "Good! Next?" Approves the shown complete R130 low/medium/high one-second
attacks and target-facing head. See review/head_target_r130/approval.json for
exact native/equipped scene and video hashes. Preserve this set; do not repeat
its windup/speed/head corrections without new direction. Remaining before export:
empty saddle bow case on bow-in-hand actions, weapon changeover/transitions,
final melee pairing/native clocks and eight-facing/layer/variant coverage.
R108 front-left standing cape review has no separate verdict; original eight-aim
body motion approvals remain valid. U-BOR-02 remains open for final assembly
and game acceptance; no art export or installation is implied.


## R131 empty shooting bow case (2026-10-07)

PROPOSED equipment state for author review. Same approved case and saddle
straps added, empty, to the exact R94 forward standing shot. Compare against
the unchanged approved R130 medium thrust with bow stowed. This is NOT an
animated draw/stow transition; do not mark that requirement complete.
Fresh 241 whole/half phases cover 144 distinct visible meshes including changing
bowstrings: original geometry/topology/UV/material slots/visibility preserved;
case-body against every active visible mesh has zero sampled triangle crossings.
Rolled-lip/strap contacts, other bow aims/gaits/idles/facings/variants and final
native/export/install scope stay open. Source approvals are retained.
See review/empty_case_r131/README.md and review_manifest.json. Not installed.


## R131 equipment-state approval (2026-10-07)

Author: "That's good I think, next?" The shown matching empty/cased bow case
placement is accepted. Exact media/scenes: review/empty_case_r131/approval.json.
Preserve R131 shooting and R130 attack endpoints. Next review item is the actual
bow-to-spear equipment changeover, starting from the approved low bow hold and
ending at the approved melee carry. Native carrier has no equipment-transition
block: existing MELEE_ENTRY_ROUTE.md is only a proposal, not an implemented
animation. No ready-made draw/sheath/equip source was found in the installed
library search by those names. Human-reference adaptation and connected hand/
body/prop motion remain necessary; no new transition has been built or approved.
Other actions/facings/variants, native timing/layers/export/install remain open.
U-BOR-01 remains open, with this specific 3D equipment-state approval credited.


## R132 bow-to-spear transition draft (2026-10-07)

**PROPOSED first motion review:** [complete three-angle transition](review/transition_r132/README.md).
Actual 2.8-second bow stow / spear pickup / ready recovery rendered at30fps.
169 reopened integer/half-frame samples retain original fingers, calibrated arm
guards, 17 static meshes and hidden legacy sources. Inverse outfit bind uses
explicit source indices and original weights. Existing approvals stay intact.
Late recovery still has a 28.93-degree arm step; fresh cape physics, sling/release
and equipped clearance remain open. No smoothness, game readiness or author
approval claimed. No export/install. U-BOR-01 remains open.


## R133 spear-and-shield riding review (2026-10-08)

PROPOSED complete source gallop with approved R130 level lance-ready grip,
round shield on the forearm and bow cased at the saddle. Fresh cape, all
curve-based case details, reopened preservation/attachment checks and full-horse
production-material media: [R133 review](review/lance_riding_r133/README.md).

Latest author instruction supersedes earlier R130-R132 changeover gates:
weapon states switch instantly; no draw/stow/catch animation is required.
The approved R130/R131 states remain protected; R132 is retained history.
[Current remaining tasks](review/lance_riding_r133/TODO.md) distinguish source
approvals from final export, installation and gameplay acceptance.
R133 author verdict, slower playback and all other delivery gates remain open.
No sprite export or installation has been performed.


## R134 lance length and R133 motion approval

Author approves the shown R133 riding motion: "The animation looks good."
Exact approval: review/lance_riding_r133/approval.json.

R134 proposes a 15-percent longer lance across fifteen current scene copies,
with unchanged original motion, grip and metal-head shape. Full action and
equipment review: review/lance_length_r134/README.md and review_manifest.json.
New length verdict, all final facings/layers/variants, source-to-native event
pairing, export and installation remain open. No game launch or install.


## R135 bow/case saddle attachment

Author rejects floating bow/case from the front. R134 source remains protected.
Proposed complete case/bow fit inward and aft, with two real leather saddle
straps. Exact case display clock is reused for small captured fittings, rather
than independently interpolating them at the gait join. Reopened49 whole/half
poses check real endpoints and protected original motion/other visible surfaces.
Complete native material front/side/loop review: review/bow_mount_r135/README.md.
Author source verdict, other action/variant propagation, final export/timing and
live acceptance remain pending. No game launch or install.


## R135 bow mount source approval

Author: "Excellent! What do we need next?" Shown R135 bow/case saddle fit is
3D-APPROVED; exact source/media in review/bow_mount_r135/approval.json.
Next uncompleted source task: spear-ready stationary rest and attentive states,
shield carried and bow cased. Other actions/variants, export and live QA pending.
No game launch or install.


## R136 complete saddle fitting and spear idles

Thirty current source copies now use the R135 approved case fit, with an empty case for all16 relative bow aims. Original model/motion/masks remain protected. Both deaths retain their full native drop and original grounded case surface; whole/half endpoint checks include the release boundary. Two new spear-ready stationary idles reuse the complete seated source clip and approved lance arm, with original fists, fixed limb lengths and fresh six-cycle capes. Saved native and equipped audits each cover641 phases per idle; complete three-camera media and action sheets are in review/equipment_idle_r136/README.md. Internal failures and corrected regressions are retained in INCIDENTS.md. All related issues remain open for author verdict, coat/shield/facing export, runtime assignment and live acceptance. No game launch or install.


## R137 upright rest and lift

PROPOSED: author requests upright relaxed spear plus visible lift. The complete
1.5-second lift and10.667-second rest use guarded native whole-arm targets,
unchanged fists and full seated source motion. Fresh cape simulations and
three-camera native previews are in `review/upright_rest_r137/README.md`.
Body/horse joins are exact; continuous cross-action cape joining, author verdict,
all variants/facings, sprite export and game routing remain pending.
No game launch or install.


## R137 upright rest and lift: author source approval

Author: "Excellent! I like it. What's next?" The shown upright relaxed idle
and complete lift are 3D-APPROVED. Exact source/media hashes are in
`review/upright_rest_r137/approval.json`; the original review manifest is frozen.
Next: review R136 attentive spear idle. Residual lift cape contact, cross-action
cloth joins, variants/facings, sprite export, native routing and game QA remain
open. No game launch or install.


## R136 attentive spear idle: author source approval

Author: "Good, next?" The complete shown attentive idle is 3D-APPROVED.
Exact GIF and native/equipped scene hashes are in
`review/equipment_idle_r136/attentive_approval.json`. R137 approved upright
rest/lift remain current; the older R136 relaxed spear pose is superseded.
Next: cross-action cape continuity/contact cleanup, then final variant/facing
bank and native export/game QA. Other R136 actions are not approved by this
verdict. No game launch or install.


## R138 directional sprite consolidation

Author: Well lets begin then. Existing cape/action approvals remain intact.
Frozen29 equipped inputs and source clocks: game_ready_r138/inputs.json.
Eight-facing native Cycles layered proof: game_ready_r138/spear_relaxed_native_eight_facings.jpg.
Full base action export staged from committed inputs; original 3D team shaders
and geometric shadows retained. Coat/shield variants, native independent
gait/shot clock assignment and author game QA remain open. Cross-action cape
observation is a final export/integration check, not a new art-review gate.
No sprite installation or runtime/game changes.
## R143 source approval and R144 stowed-lance review (2026-10-10)

Author: "Good! next?" approves only the shown R143 balanced entry/gallop/stop
action; exact frozen source/media: review/rider_balance_r143/approval.json.

R144 PROPOSED: full current lance secured behind rider right shoulder by two
saddle-clock leather loops during bow fire. All16 standing/moving aim sources
preserve original model/shot motion, fists, shader/UV/key data and R143 approval.
Failed matching-only and independent-phase fits retained. Saved C checks cover
976 full-action poses,23424 carry/upper-shot and9216 carry/horse sampled pairs;
four complete native forward/rear standing/moving actions shown in two views.
See review/stowed_lance_r144/README.md and review_manifest.json. Source verdict,
lower-layer exporter/equipment assignment, full accepted variant/facing banks
and failed R138 game integration remain open. No R144 export or install.
## R145 lance-carry handling research and R144 source rejection (2026-10-10)

Author rejects static spear carry and asks for historical handling research. R144 rigid saddle fitting remains frozen, uninstalled and AUTHOR REJECTED. R145 documents Byzantine back/shoulder carrying, midshaft thongs and the separate Muslim under-thigh method; sling geometry and natural sway are proposed reconstruction, not a completed candidate. See art/border_rider/review/lance_carry_research_r145/README.md and AUTHOR_REJECTION_2026-10-10.json. R143 balanced riding and R135 saddle bow-case approvals remain protected. Dynamic supported carry/source review, complete variants/layer export and installed acceptance remain OPEN; no weapon-swap animation, manual mode or ground retrieval system requested.
### R157C author approval - 2026-10-13

Author: "Good, that's right". Shown complete stationary-forward lance back-slide motion/placement approved only. Frozen source and shown GIF bindings: review/back_slide_r157/approval.json. Preserve original actors/actions. Cape/sling/gear contacts and all other aim/riding/clock/variant/export/install/live gates remain OPEN. No source promotion or installation; Claude remains general unit owner.
### R158 far-right/rear motion review - far-right fit FAILED, 2026-10-13

Complete standing_aim_3 J and standing_aim_4 D native loops;477 saved quarter phases each. Rear D has zero sampled hard crossings. Far-right J has25 Upper outfit crossings and194.7mm maximum torso separation; source/export gate remains FAILED, motion preview only. Original actors/materials/actions and approved R157C forward retained. Bindings: review/directional_back_slide_r158/review_manifest.json. Sling/cape/gear contacts, author verdict and all bank/install/live gates stay OPEN. No source promotion or installation. Claude remains general unit owner.
### R159D greater far-right clearance - PROPOSED, 2026-10-13

Author asks more lance clearance on standing_aim_3; one coherent turn-driven slide increased0.15 to0.34m rearward plus0.38m lateral upper-guide travel, original rider/hands/horse/material/actions retained. Baseline RED25 hard crossings; trial A self-rejected40 and C4 equipped bow crossings. New complete saved ten-part hard guard includes bow:477 quarter phases zero hard lance/rider/horse/bow crossings. Complete native three-camera full/close40-frame loops inspected. Source/audit/media/backup: review/far_right_clearance_r159/review_manifest.json. Original forward R157C approval and shown rear-left R158D narrow approval preserved. New far-right visual verdict and recorded sling/cape/gear contacts remain OPEN; no free native physics claim or other bank/export/install/live acceptance. No installation.
### R160 all-eight stationary carried-lance review - PROPOSED, 2026-10-13

Author approves shown R159D far-right lance motion only. Preserve exact R157C forward/R159D far-right/R158D rear-left sources and pixels. Five new R147 actor copies share approved torso-local carry references; all original actor/horse/fist/UV/material/visibility/action records and nine evaluated actor poses retained.239 half-phase keys and477 reopened quarters per new direction, zero hard lance/rider/horse/bow crossings. Eight distinct relative aims, full4-second/40-frame Cycles front-quarter/full-horse and rear/close overviews, sixteen complete decoded direction/view sheets inspected. Exact bindings: review/all_eight_back_slide_r160/review_manifest.json. Five new source/combined bank verdicts, recorded sling/cape/gear contacts and all other riding/clocks/variants/layers/joins/export/runtime/install/live gates OPEN. Fitted geometry, not free physics; no installation. Claude remains general owner.
### R160 approval and R161 moving-forward carry - 2026-10-14

Author: "That'll do. Let's continue working on animations." Shown all-eight standing carried-lance placement/sliding accepted only; exact receipt review/all_eight_back_slide_r160/approval.json. Next complete moving-forward carry PROPOSED: review/moving_back_slide_r161/README.md and review_manifest.json. Same actual source horse/rider/shot/hands/materials/actions and9 evaluated poses retained.239 half keys and477 reopened quarters, zero hard shaft/rider/horse/bow crossings; bearing follows real moving saddle surface. Complete4-second/80-frame native full-horse and close loops, eight decoded complete view sheets inspected. Source backup verified. Author new-action verdict, other7 moving aims, full sling/cuff/cape contact finishing, independent clocks/layers/variants/facings/joins/export/runtime/install/live QA remain OPEN. No installation; Claude general owner retained.
### R161 approval and R162 all-eight riding shots - 2026-10-14

Author: "Good, let's see the other shooting directions while riding." Shown forward carry approved only; exact receipt review/moving_back_slide_r161/approval.json. R162 compares all8 distinct relative moving shots, reusing forward scene/pixels exactly. Seven new direction-matched carries preserve original actors/fists/horse/UV/materials/actions and9 evaluated poses each,239 half keys and477 reopened quarters per selected source, zero hard shaft/body/horse/bow hits. Two rear A fits retained as failed horse-clearance evidence; separate smooth B fits preserve right saddle bearing and entry/recovery. Complete4-second/80-phase native full-horse/front-close/rear-close comparison and decoded whole-action review: review/all_eight_moving_back_slide_r162/README.md and review_manifest.json. New seven/combined author verdict, full gear contacts, independent clocks/layers/variants/facings/joins/sprites/runtime/install/live QA remain OPEN. Source backups verified; no installation. Claude general ownership retained.
### R162 all-eight riding-shot author verdict - 2026-10-14

Author: "That's good, approved! What work remains?" All eight shown relative riding shots/carry fits are now 3D-APPROVED; exact sources/media: review/all_eight_moving_back_slide_r162/approval.json. Standing R160 and all prior source approvals retained. Main motion sources exist; remaining delivery gates: full sling/cuff/cape contacts and equipment continuity; independent horse/rider clocks, layer membership and seat anchoring (double rider/flicker); complete8x8 bow/facing and six-coat/accepted-round-shield variant export with 3D team masks/shadows; native timing/state/transition/death/disease integration; melee-first gameplay and committed install/live QA including recruitment/editor/save/stock isolation/dialogue/balance. No manual bow/lance swap animation required. U-BOR-01 remains OPEN for delivery, not for this author verdict. No new motion or game writes.
### R163 other-action equipment check - 2026-10-14

Author: "Ok, 1 seems fine, let's see the other actions just to be sure." Complete current fitted-case level/high/low thrusts, victory and both deaths rendered read-only (540 native frames, two cameras, exact endpoints, source timing retained); reused exact approved R137 rest/lift, upright R142 attentive and balanced R143 start/ride/stop source pixels. Four labeled loops and15 complete native/decoded sheets inspected: review/other_actions_check_r163/README.md, review_manifest.json and SELF_REVIEW.json. All six scenes and reused frame hashes unchanged; no new fitting/physics/motion. Author verdict on propagated equipment pending. Prior motion/R160/R162 approvals retained; no manual swap animation gate. Independent clocks/layers/cloth joins/variants/export/install/live gates OPEN. No game changes.
### R163 approval and R164 independent playback/layers - 2026-10-14

Author approves the shown R163 other actions/equipment; exact receipt review/other_actions_check_r163/approval.json. Original scenes/media and prior approvals retained. R164 is a separate source candidate, not installed: runtime/border-rider-actions/correction_r164/README.md. Reproduced standing-seat, rider-clock, early-arrow and late-Preview repaint failures, then corrected separate simulation clocks, standing/moving seat anchors, native release sampling, pre-camera repair and64-phase banks. Native forward pilot64x8 has zero upper pixels in all512 lower semantic frames; standing far-right64x1 and six complete counter-driven movies cover three independent gait offsets. 20480 pivot/coverage combinations and final eighteen decoded sheets reviewed. Numeric/fixture evidence does not certify full artwork or live pixels. Complete29-action/variant export, cloth/transition joins, deployment, coexistence and author game verdict remain OPEN; no game/audio/native state writes. Claude general ownership retained.
### R164 paired-pilot verdict and R165 full base export - 2026-10-14

Author accepts shown R164 moving-forward paired native playback only (production/r165/pilot_approval.json). Frozen29 base actions/13736 phase-facing pairs, original scenes/recipes/materials/cloth preserved. Hidden single-worker full export started; source/progress/memory/disk safeguards and first startup failure/regression are in production/r165/README.md and EXPORT_STARTED.json. Reuse only full verified forward512-pair raw/finish/atlas/semantic receipts; other directions export all eight facings. Complete lower semantic audit and native mask/pivot/round-trip proofs precede packaging. Full base completion is not yet established; six-coat/round-pattern export and pools, cloth/state joins, disease, staging/install and author live QA remain OPEN. No game/desktop/runtime/audio changes.
### R166 full horse/shield bank - SOURCE CANDIDATE, 2026-10-14

Author requires every approved6 coat/7 Sentinel round pattern before another game test. Frozen29 sources preserved;319 changed-layer jobs and377-entry complete-package gates: production/r166/README.md. Own0.1.3 persistent independent pools and per-layer cache code have offline checks with explicit synthetic/native boundaries: runtime/border-rider-actions/variants_r166/README.md. R165 base waits for capacity; new native variant pixels/assembled review/residency/committed build/staging/install/author live verdict remain OPEN. Existing approvals retain their scope; no game/desktop/other-unit changes.
### R167 queue recovery - 2026-10-15

Second base RAM stop and retry-process-state error preserved/reproduced. Corrected actual Windows retained-handle regression;7 queue checks PASS. Own12GiB stable30s native launch floor, live2GiB reserve unchanged; all29 scenes/camera/render/material inputs retained. production/r167/README.md and RECOVERY.json. Base remains1/29 complete, new variants0/319; no installation/game/desktop changes or author test request.
### R168 private frozen helper and storage-safe restart - 2026-10-20

Shared helper source drift stopped R165. Exact original helper now bound only in native child; current shared storage helper untouched and old review entry disabled. Actual1phase/eight-facing32-image native comparison: alpha/IDs/camera/seats/shadows exact, one RGB beauty pixel differs one level; full bank not proven. Probe intermediates removed.8 queue tests; current200GiB-plus-peak storage guard and child-only environment verified. production/r168/README.md and RECOVERY.json. Base1/29, variants0/319; export/review/residency/install/silent candidate startup/author QA still OPEN. No source model/runtime/game/desktop changes.
## Delivery R170 - 2026-12-08 (source-only)

All29 approved source scene hashes verified unchanged. Save ownership, save-failure preservation, world/load presentation epochs and bounded corrected-sprite retention are source-verified (26106 assertions, including current installed metadata). [R170 delivery audit](production/r170/README.md) separates the remaining gates:11/29 historical complete base actions; standing_aim_3 assembled approval preserved but semantic gate pending;0/319 changed variant layers; all6 coats/7 round shields required; current DDS/Heraldry/residency integration pending; fresh SE currency gate OUTDATED2.14.6 vs2.15.2; native export resource floor unmet/alternate CPU route unqualified. No new render, install, silent game launch or author acceptance.
## Export timing and coat finishing R171 - 2026-12-09

Measured old work and verified a faster post-render route. The same full 512-frame coat-packing fixture took 5.09s versus 149.92s after the shared shadow archive build, with exact atlas pixels and frame table. [R171 timings](production/r171/README.md) include the separate pending render comparison. All required actions and appearance variants remain in scope. No new appearance render or installation.
