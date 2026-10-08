# Hoplite action authority

Follow the root and art instructions. For digging/shovel work, read
`actions/DIG_CURRENT.json`, `actions/dig_complete_r13/README.md` and
`actions/dig_safety_r10/FORMAL_REVIEW.md` first. R13 now contains a complete
equipped review candidate and a tested shared body bank; author approval and
game installation remain pending. Use the final scene named in DIG_CURRENT,
not the R13 preliminary grip/shield studies or R11/R12 experiments.
The author rejected R9. R8 is also an invalid new-authoring baseline under the
formal total-forearm-roll audit. Historical numeric passes are not approval.

Start new digging work from the protected R13 scene in DIG_CURRENT, not
the old R5-R9 animation/profile. Load `actions/dig_complete_r13/session_r13.py`
against its frozen profile and contact calibration before fitting. Use
the transactional complete-pose gate before keying; do not apply old FK fits,
call `b1.Ctx()`, rotate the deform wrists directly, add a grip-neutral offset,
widen limits, regenerate the profile from a trial, or disable protection to
reach the shovel. Infeasible targets require a different coupled body/tool pose.

R10 is a historical protected reference pose and verified refusal mechanism, not a corrected
digging animation. Its dig key/save gate deliberately refuses uncalibrated tool
contacts. Complete actual palm/shaft-surface calibration and equipped multi-angle
review in a separately documented revision before replacing that gate. Preserve
the sealed anatomical bounds; do not replace rejection with success labels.
Any new contact calibration must have actual opened evidence, not a guessed
knuckle-normal sign or a matching body-bank transfer.

R11 wrist-only source calibration supersedes the R10 near-straight 8-degree
task cap for this repair; read dig_rebuild_r11/WRIST_CALIBRATION_CORRECTION.md.
R10 files remain immutable. Use the separately frozen R11 source profile, its
30/12 elliptical native wrist guard, unchanged forearm/elbow/knee/body protection
and original fists. This is not permission to expand a fitted trial's bounds.

R12 supersedes the experimental R11 authoring reference: read
actions/dig_human_r12/CALIBRATION.md. Its shoulder neutral is independently set
to torso-down/elbow-forward before fitting, rather than the unequal carrying
pose. Use its sealed complete anatomical guard, wrist ellipse and original
fists; preserve the R10/R11 history and never widen a fitted R12 trial.

R13 is the current functional source calibration; read
actions/dig_complete_r13/CALIBRATION.md before fitting. It additionally corrects
the hip-flexion placeholder that prevented a planted crouch, while retaining
the signed knee hinges, ankle bounds, no calf twist/stretch and actual thigh
cone. Use its frozen profile and guard. Earlier revisions are history, not
accepted motions; no fitted R13 trial may change its source limits.

Keep approved appearance, movement, combat and installed gameplay separate.
R5-R9 native banks are quarantined for new transfers. Their historical files and
receipts remain evidence; they cannot be handed to other units as accepted dig.


Latest author correction, 2026-10-05: R15 is rejected for changing the correct left underside grasp while adjusting the elbow. R16 is a static study preserving the entire R14 hand/tool transforms and right arm/body. Read actions/DIG_CURRENT.json and actions/dig_elbow_r16/README.md before continuing. Keep the exact accepted grasp locked; palm-facing/contact scalar passes are not permission to change its wrist orientation or shovel angle. No full-loop or costume acceptance is recorded.

Latest author correction, 2026-10-05 (on R16): repair the sleeve/arm gap in the model; right elbow higher; left elbow less toward the chest; "The hand's grip is correctly oriented on the shovel for both hands, but the body, arms, and stance will need tweaking." R17 (actions/dig_r17/README.md) locks BOTH hand matrices relative to the shovel and refits body, clavicles, neck/head, legs and shovel placement; the padded sleeves carry sleeve_join_r1 (../sleeve_join_r1/README.md), enforced by contact_guard_r17.py. Continue from DIG_CURRENT.json current_grip_study. Do not edit the grasp relative to the shovel; move the body or the shovel instead.

Latest author direction, 2026-10-05 (on R17): the sleeve fix is a MODEL repair ("I don't want a gap"): sleeve_join_r1 is applied to the master model (sleeve_join_r1/model/hoplite_sleeve_join.blend), the six installed pattern scenes (build_all.ps1) and the dig branch; apply it to any new Hoplite scene before export. Dig: right foot back, knees and torso bent, "shove the shovel in and lift up the mud": R18 (actions/dig_r18/README.md) covers game phases 2-13 with the shovel riding the chest (the accepted left grasp has no arm slack) and all torso pitch about the shovel's horizontal axis (a shovel roll fails the left palm support check). Next: throw (14-15) and recover (1).

2026-10-05 (on R18): the blade enters beside the INSIDE of the left foot. R19 (actions/dig_r19/README.md) does this with a near-vertical shaft and a blade-vs-leg clearance check (clearance.py). Its lift is capped at ~6 cm by the guard's 120 deg/s joint speed (legs only; the left forearm has no twist room for the arms to lift). Do not widen the speed limit or change the grasp without the author's choice.

2026-10-07, hand-off to Codex: read CODEX_HANDOFF_2026-10-07.md first. The R20 primed key pose v14 (tag hoplite-dig-primed-v14, actions/dig_r20/key_primed_v14.json) is the author-approved dig starting position; the R20 stroke v1 animation is REJECTED ("We're not going to use this animation, it's not good."). No R13-R20 dig motion is accepted; the installed game dig/fill stays B4.

2026-10-07, R21 motion: read actions/DIG_CURRENT.json and
actions/dig_motion_r21/README.md for the new review candidate and dense shared
human bank. R21 starts and ends at the exact approved R20 primed v14 pose;
both complete hand-to-shovel matrices and all fingers remain fixed. Body/tool
accommodation uses the R20 source-calibrated physical hand axes on its plain
master, as directed in the handoff; the historical R13 guard is not its authoring
source. R10-R13 files and bounds remain immutable. R21 is PROPOSED pending the
author's multi-angle review, with its saved-scene and media receipts under
review/dig_motion_r21/. Do not treat its shared bank as an approved game action
or apply older fixed-ten-fps phase adapters to its dense sixty-fps review motion.

2026-10-07, R22 arm-first correction: R21 motion is rejected for torso pumping.
Read actions/dig_arm_drive_r22/README.md and actions/DIG_CURRENT.json. R22 is a
PROPOSED empty-shovel approach/press/lift/recovery study, not a finished dig. Both
approved p14 hand matrices and grip stations stay fixed; no hand slide this pass.
The right elbow extension now occurs during descent. Fist-to-helmet proximity
and steeper shaft remain author review points; soil/pry/load/deposit follows.
R21's full body bank is quarantined for new transfers; no approved shared dig
exists yet. Installed B4 and all historical R10-R21 files remain unchanged.

2026-10-07, R23 stronger drive: the author acknowledged R22's general motion but
requested more shoulder/elbow movement and deeper insertion. Read
actions/dig_deep_drive_r23/README.md and actions/DIG_CURRENT.json. R23 is a
PROPOSED stronger fixed-grip contact/deep-drive/empty-lift study; both complete
approved p14 contacts, fingers and wide stations stay unchanged. Ordinary
clavicle/shoulder/elbow accommodation uses original limbs and bounds. Soil marker
is render-only context; actual load/pry/deposit and the approved shared full dig
remain pending. R22 acknowledgment is limited to general motion, not full action
approval. Preserve R10-R22 history and installed B4.


2026-10-07, R24 lever correction: R23 was rejected for squatting with insufficient
arm movement. Read actions/dig_lever_r24/README.md and actions/DIG_CURRENT.json.
R24 is a complete PROPOSED equipped shove, lower-hand-supported handle-down /
blade-up lever, dirt load and lateral release, then empty recovery. Preserve both
entire p14 hand-to-tool matrices, fingers, wide grip stations and immutable source
assets/limits. The lower-socket controller fixes the lower fulcrum during the
lever. Projected total forearm twist is unwrapped before half-twist sharing to
avoid compensated 180-degree forearm/hand flips; this changes no hard wrist bound.
Native mesh and sampled pixel reviews have separate coverage and limitations in
the pinned manifest. Author review remains pending; do not promote a shared bank
or export/install from this preview. Installed dig/fill remains B4.

2026-10-07, R25 direct arm thrust: the author rejected R24 because its right elbow
stayed high at insertion. Read actions/dig_thrust_r25/README.md and DIG_CURRENT.json.
R25 B is a PROPOSED 1.8s direct entry and complete empty recovery, with an earlier
arm-down/front key before the deep body hinge. Preserve exact p14 grasps/fingers
and original wrists, limbs and source assets. 217 full/half checks and 109 native
mesh samples pass their scope; inherited source contacts and visor overlap remain
recorded. Review packet: review/dig_thrust_r25/. No full digging approval, new shared
bank, export or installation. Loaded lever/lift/toss follows entry review.

2026-10-07, R26 arm push: R25 was author-rejected for body-led bending. Read
actions/dig_arm_push_r26/README.md and DIG_CURRENT.json. R26 D is a PROPOSED
1.8s arm-driven insertion/empty recovery with root/pelvis/spine held p14. Right
entire grasp is fixed; the prior conditionally authorized LH axial shaft slide
keeps source palm orientation and every finger, with exact source endpoints.
Original bounds/lengths/rests/scales remain; left clavicle timing clears added
upperarm contacts. 217 full/half checks and all109 native mesh poses pass scope;
only inherited p14 join contacts remain. Actual54 sampled images reviewed. Full
dig/fill and U-HOP-02 remain open; no approved bank/export/install, B4 unchanged.

2026-10-07 latest author correction on R26: shovel became too vertical. Read actions/dig_end_pose_r27/README.md and DIG_CURRENT.json. Restore the exact approved p14 starting stance and work ONLY on the static destination; the author defers all in-betweens. R27 is a proposed one-frame end pose with45degree slant, original palm/finger orientations and conditional LH axial slide. No new motion/full dig/shared bank/export/install approval; B4 remains unchanged. Do not resume R26 interpolation or infer destination approval from native checks.

2026-10-07, R28 near-lockout static correction: the author rejected R27's upward,
deeply folded right elbow. Read actions/dig_end_pose_r28/README.md,
review/dig_end_pose_r28/FAILURE_REVIEW.md and actions/DIG_CURRENT.json.
R28 C is a PROPOSED one-frame destination from exact approved p14: right flexion
25.000086 degrees with a down-facing bend pole, 45 degree shaft slant and ground
contact. Preserve the full RH grasp, both palm/radial orientations, all fingers,
source assets/rests/lengths/scales, planted feet, back-shield mount and original
hard bounds. LH 34.61 cm axial-only travel uses the prior conditional permission;
10 degree working lean and 5 cm hip support are static accommodation. Apply the
frozen fitted elbows through the native guard; trial A's three right sleeve
crossings remain failed evidence, while C's four scoped pairs are clear. Those
checks exclude proximal upper arms/intentional joins and do not approve a motion
or the author's destination verdict. Keep R27 history, installed B4 and U-HOP-02
unchanged/open; no animation, interpolation, recovery, bank, export or install.

2026-10-07, R29 buried static finish: the author requested both backswing and
shove finish, actual ground entry and multiple angles. Read actions/dig_end_pose_r29/README.md,
review/dig_end_pose_r29/FAILURE_REVIEW.md and actions/DIG_CURRENT.json. Exact approved
p14 backswing is unchanged; the PROPOSED_AUTHOR_PENDING finish places the nominal
tip 8 cm below ground and actual blade bottom 9.6 cm down, with right flexion about
25 degrees and the retained down-facing bend. Full RH grip, LH source orientation
and 34.61 cm conditional axial station, fingers/assets/rests/lengths/source feet
and back-shield mount remain protected. Common upper-body/tool translation makes
a 13 cm hip drop with 10 degree lean; this more crouched static finish is not proof
that arms supplied a shove. Body workspace preference expanded; original hard arm
and 4-135 degree forward-knee bounds remain unchanged. Hip/ankle cones and roll are
not certified. Four scoped mesh pairs are clear; C contact-to-burial is axial,
but the overall backswing chord and animation are unproven. Review eight CPU images
and pinned native/pixel receipts; keep author verdict pending, U-HOP-02 open and
B4 unchanged. No interpolation, recovery, approved bank, export or installation.

2026-10-07, R30 connecting shove trial: read actions/DIG_CURRENT.json and actions/dig_thrust_r30/README.md first. User "Ok, give it a shot" authorizes one p14-to-R29 approach/shove trial only. B native/half145 checks pass and three camera sequences reviewed; author motion verdict pending. Exact p14 source/grips/fingers protected, LH axial slide only; original caps retained. Left garment joins explicitly scoped. Lift/toss/recovery/full dig/fill and shared bank remain open, B4 unchanged; no sprite export/install. Packet: review/dig_thrust_r30/manifest.json.

2026-10-07, R31 lower working hold: read actions/DIG_CURRENT.json and actions/dig_pose_r31/README.md first. R30 author style correction is preserved; current_motion is null. Proposed lower static pair uses LH actual shaft midpoint with effectively zero endpoint slide and no added torso lean, with deeper knee support and forward ready elbow. Independent saved-pair protected source/original caps checks PASS; all four selected actual equipment mesh pairs clear at both poses; eight views reviewed. Start LH wrist margin0.0504degrees needs intermediate guards. Author pose verdict and connected motion/full dig/fill/shared bank remain open, historical p14 approval and installed B4 unchanged. Packet: review/dig_pose_r31/manifest.json.

2026-10-07, R32 closer shovel finish: read actions/DIG_CURRENT.json and actions/dig_pose_r32/README.md first. Current review is ONE nearer buried finish only, rigid tool15cm inward with same angle/height/roll/full source grips and midpoint LH. Independent native original caps/assets/fingers/body/legs/feet/shield/contact checks PASS, all four selected distal actual skin+sleeve pairs clear; four matched final views reviewed. No closerstart saved: fixed/lateral/lower trials still intersect LH/armor; R31start retained reference. Author finish verdict and all closerstart/connecting/full dig/fill/shared bank remain open, p14 approval and installed B4 unchanged. Packet: review/dig_pose_r32/manifest.json.

2026-10-07, R33 near-body initial dig hold: read actions/DIG_CURRENT.json and actions/dig_initial_pose_r33/README.md first. Current review is ONE initial static hold; current_static_initial_pose owns it, current_static_end_pose and current_motion are null. Actual working haft2.54cm from outfit with29cm within5cm; elbows86/92degrees. Source complete grips/fingers/LHmidpoint and original caps/assets/torso stance/feet/backshield preserved. Independent saved-native originalmechanical/geometry/nearbody/comfort checks PASS, all four selected actual distal skin+sleeve equipment pairs clear; five native images reviewed. Author initial verdict and finish/connecting/full dig/fill/shared bank remain open; historical p14/B4 unchanged. Packet: review/dig_initial_pose_r33/manifest.json.

2026-10-08, R34 reset initial digging pose: read actions/DIG_CURRENT.json and actions/dig_reset_r34/README.md first. R34 v4 proposes ONE initial static pose: LH underhand/RH overhand source-derived closed grips, downward blade beside the inside/right of the left foot, and a 9.91 cm minimum sampled working-haft gap. Frozen wrist/native twist/shoulder/clavicle checks and independent source/contact/foot/equipment/shaft/blade/forearm checks pass. Five native images reviewed. Original tucked-LH supination floor remains explicitly RED under the named prospective task correction; physical NativeGuard is unchanged. The forward hunch and visible LH sleeve/coat patch remain author-review concerns. Author verdict pending; full dig/fill and sharing remain open, installed B4 unchanged. Native source and review: art/hoplite/review/dig_reset_r34/initial_v4/manifest.json.
