# Icon Bearer Thrust Trial R29

2026-10-15, X-ORDERS-03. Author requests: "Try the thrust from the icon bearer".
R28 E is AUTHOR REJECTED ("That doesn't work at all"); its exact scene, receipts
and media remain preserved. The original Vanguard audition was also criticized
as robotic. Earlier local approval notes are not evidence of current quality.

## Result And Boundary

**BODY TRIAL, EQUIPPED MOTION FAIL. Not exportable or approved.**
The saved native upper-arm/forearm directions match the actual Icon source at
145 half-frame poses, maximum vector error 6.10948e-7. This is not complete
weapon-motion fidelity: preserving the knight's original wrist and grip sends
the blade through the shield at six windup samples, frames127.5..130.0. Maximum
blade-axis difference from the donor is55.4212 degrees. The asynchronous question
about changing the sword's angle in the right-hand grip has not been answered;
no such change was made. A preselected choice is not authorization.

Saved candidate:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_a/inspection_precloth.blend`

SHA256: `0a42475ad0d2b0843f4bfd48d41fd118c3137e9aa41377c4edd96a917ef5913d`.

Action121..193,30FPS,2.4 seconds, complete preparation/drive/recovery. No artificial
connector, slowdown or long cloth hold. The action starts/ends in the source-arm
guard; connection to the knight's common ready remains OPEN. The original native
left shield support is retained rather than copying the Icon's banner arm.
Garments are hidden for body review, not presented as newly simulated cloth.

## Actual Sources

Protected knight: R23 alert_m frame121, native Templar78-bone rig, original R11
equipment/grips, R16 colours. Source scene SHA:
`1f7692b15fe2bc9f49f6755587a0bfce6f2c3b782eed5555b75da47d1ebd2f7b`.

Actual Icon R94 BODY scene:
`D:/CodexArtReviews/icon_bearer_thrust_r94/icon_bearer_thrust_r94_BODY.blend`,
SHA `537de8c1f5581c2e19ffbd500c8bac4cb87b7c59c168ecd79c2d4c8605ac3a34`.
Shared_Humanoid_CC0_Rig has65 bones, not the knight's rig. Action
`IB_R94_Thrust_Approved_R48_Alert`, frames85..157; actual body is R61-derived.
The extra frames157..277 are cloth settling, not a four-second combat hold.

Original outfit preview is from exact saved R94 Cycles frames, bound to final
scene `8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560`.
Its old receipt misleadingly names walk_* files; source_preview.py verifies
the actual thrust GIF SHA before extracting the unchanged37 action frames.
Three complete source sheets were inspected. Original timing is retained;
2.47-second GIF includes a70ms duplicate endpoint beyond the2.4-second motion.

Underlying human-authored coordination reference is Quaternius CC0 UAL1
Punch_Cross, SHA `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
R61/R94 is a locally AI-adapted performance, not untouched fencing footage or
mocap. Local R61/R94 approval records are source context only. The source's
25-degree sword cant and exceptional wrist correction are Icon-specific;
they do not authorize loosening the knight's original constraints. No donor
sword geometry/materials (IB_Spathion, restricted Magpie asset) were copied.

## Checks And Remaining Failures

- Fixed native limb lengths, offsets, original fingers/wrist/mounts, mesh/UV/
  weights/material/image/rest signatures and original joint bounds preserved.
- Reopened145 half-poses: native right-arm guard passes; maximum half-frame
  native rotation step6.18222 degrees, mount matrix error3.81470e-6.
- Actual blade/shield triangle pairs24,46,61,68,56,42 at the six failed samples.
  Other scoped sword/body/helmet/glove, shield/body/helmet and forearm/torso
  triangle contacts are zero. Triangle tests do not prove solid containment,
  strap compression, complete anatomy or continuous-time clearance.
- Ankle-target error2.087952e-5 slightly exceeds the existing2e-5 audit bound.
  It remains a failed gate; no tolerance was widened to produce a pass.
- Return to this action's own initial guard has world error4.76837e-7; this is
  not proof of a join to the existing alert action.
- Sole minimum right0.0114220, left-0.00245983 scene units. The latter is within
  the stated5mm local ground-review tolerance, not an exact zero-ground result.
- Arm source fidelity passes separately; equipped-motion audit fails. Neither
  establishes author acceptance or a completed transferable attack.

The full37-phase native RGB sequence was inspected chronologically from front,
right, quarter, game, rear and left. Five additional body phases121,129,153,169,
193 were inspected from three views with shield/cloth hidden. The right-view
diagnostic crops the blade tip at153; arm chains remain visible. The full main
sequence includes the equipped blade. Sheet inspection is not full-speed
playback or independent review. The source's anticipation/reach/hold timing
remains for author evaluation; there is no claim that it is a natural thrust.

Native GIF:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_a_proof/icon_thrust_bare.gif`.
Label explicitly reads R29 BODY TRIAL - GRIP PENDING. No cloak bake, sprite,
runtime/install/game/desktop or Downloads changes. R26 and other actions intact.

## Reproduction And Lesson

Run inventory_icon.py against the R94 BODY source for289 quarter-poses85..157;
build_transfer.py consumes that JSON. It transfers measured limb directions
through the existing native rest-hinge calibration, not R28's endpoint search
or projected hand reach. Every key is guarded. Run audit_motion.py and
audit_source.py independently on the saved candidate with Blender5.2 headless
and `--python-exit-code 1`.
The equipped audit correctly exits nonzero; that failure must not be suppressed
by the separate passing source-direction report.

Render using ../foot_byzantine_attacks_r28/render_body.py, --precloth,
--persistent, native Cycles/mask passes and frames121..193 every2. Compose with
media.py --bare-motion --grid --animate --audit-sheets, then the R27
whole_action_sheets.py. Optional --unobstructed render is an explicit separate
diagnostic, never the equipped acceptance proof. checkpoint.py hashes/readbacks
the artifacts, reports the failures and cannot promote this trial.

Repeatable lesson: zero sampled contacts or bounded joints alone do not prove
source fidelity, and matching arm directions alone does not prove blade/grip
fidelity. Keep actual source-arm and actual equipped-blade checks separate.
An infeasible protected grip requires an explicit fitting decision, not hidden
wrist-limit changes or a claim that the transfer is complete.
