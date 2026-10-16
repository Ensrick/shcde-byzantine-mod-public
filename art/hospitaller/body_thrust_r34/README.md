# Whole-Body Thrust R34

X-ORDERS-03 remains OPEN. R33 W is AUTHOR REJECTED, not a usable attack.
Frozen scene SHA256 6a336230c18a5f03d3628b8335214fc58538510f1ebd394b72b231e5aef921f3;
source/receipts/six-view media remain unchanged at review commit9e03263866.

Author: "His elbow still sticks out too much. Bring it down and in toward his
side as he thrusts straight forward, locking his elbow out instead of unnaturally
breaking the way the body moves, that's impossible motion. It means we don't
have proper control curves or body movement".

## Contract

- Preserve original fists, physical sword and shield mounts, R11 equipment,
  R16 colors, geometry, skin, rest skeleton and native anatomical limits.
- Replace the rejected independent upper-arm rotation/tuck recipe. Define the
  hand travel, elbow guide and torso together, on continuous action controls.
- Elbow travels down and forward near the side, with one consistent bend plane.
  Finish nearly straight without hyperextension or a sudden singularity flip.
- Body/shoulder drive and weight transfer accompany the arm. The source C body
  is a starting reference, not a protected frozen motion that blocks correction.
- Preview the complete preparation, extension and recovery from six angles,
  without garments concealing the joints. No endpoint-only success claims.
- No sprites, runtime, installation, game/desktop launch or Downloads writes.

## Baseline Defects

R33's protected-grip/contact tests passed their narrow scopes, but did not
establish a natural attack. Actual peak elbow flex54.24deg/reach0.891 is not the
requested extended finish. Outward elbow0.5575 and wrist arc0.2211 remain failed.
The previous method kept other body controls exactly on the borrowed source and
interpolated arm rotations independently before a world-axis tuck. It did not
provide a stable torso-relative elbow guide through the whole thrust.

Current appearance source C0246d8ca is locally adapted Icon/Punch_Cross, not
untouched fencing mocap. The original CC0 KayKit Knight1H_Melee_Attack_Stab is a
qualitative source; its stylized proportions are not an adult-joint authority.
Runbook doctor/source discovery rechecked2026-10-15; no Hospitaller route exists.

Native passes and proposed curves must be checked against actual saved surfaces
and complete RGB motion. Preserve rejected trials and keep author acceptance,
fresh cloth, exact-ray/foot/joins/variants/export/game checks separate.

## Implemented Correction

`controls.py` coordinates pelvis/chest heading and shoulder height with an
explicit elbow-flex curve. The drive unfolds monotonically toward8deg flex,
short of hyperextension. The wrist travels on a fixed waist-height forward rail;
the original blade-to-hand transform and closed fingers do not change. A moving
torso-relative guide selects the elbow bend plane instead of a world-axis tuck.

`build.py` selects a complete connected path through native valid poses, then
replays the analytic body/hand/pole controls at every1/8 output frame. It writes
native FK plus three nonrendered, keyed input traces. These empties are diagnostic
authoring curves, not live IK constraints: change parameters and regenerate.
Original native bounds remain unchanged. Feet are refit to source targets under
the pelvis rotation, rather than letting a new hip heading drag them sideways.

The final result and its exact check states are in `checkpoint.json`. No result
is author-accepted, cloth-complete, exportable or installed merely because a
native pose or movement classifier passes.

### C Saved Readback

Scene SHA2568afe88ed3c9326825253609f7f136abc72902fc52453cfb6560b4be8aa309ab4.
Across289 saved equipped samples: no sampled triangle intersections, no protected
asset deficits, unchanged physical mounts (maximum matrix error3.815e-6), exact
ready return. Native angular increments remain under the unchanged guard.
The drive extends65->8deg elbow flex with reach0.99759; peak torso-relative elbow
outward0.21240, with the elbow at least0.46404 below its shoulder. Wrist forward
travel0.90503 on the fixed rail (error4.92e-7); actual handle arc0.06891 from the
small palm/blade orientation envelope. It is not an exact rigid handle ray.

Protected raw controls differ0. Source-C foot position error1.563e-5 passes its
existing2e-5 gate; however, the inherited earlier donor-target comparison is
6.257e-5 and still fails the overall equipped gate. This is retained as OPEN,
not relabeled passed because movement/contact subsections passed. Original
native anatomical bounds and the actual grasp were not changed. Three native
guard mutations and four separate synthetic classifier cases are rejected.

The original breeze object emits an inherited rigid-body dependency warning on
scene load. It is not proof of correct cloth: garments are hidden here, and a
fresh cloth bake remains required. Review-only camera framing was widened after
the first side-view render clipped the extended sword tip. The retained first
render is not the final preview; `render.py` uses the same native lighting and
materials with a wider fixed camera, and `checkpoint.py` checks every neutral
frame's alpha bounds for edge clearance.

## Preserved Trials And Lessons

- A flat-palm whole-body trial failed the guided native pose bank at144.5. No
  joint limits were widened. A small continuous palm/blade orientation envelope
  supplies valid native wrist/forearm motion without changing the physical grasp.
- B produced a complete low-elbow near-lock stroke and passed the movement
  classifier, but saved equipped review found a brief pommel/hip intersection
  on withdrawal. Its scene, logs and media are retained. C reduces chamber
  flex68->65deg, moving that hand forward without lifting/flaring the elbow.
- Raw FK interpolation on recovery was not equivalent to replaying the original
  nonlinear body/arm controls. Dense analytic replay keeps the recovery on that
  controller path; actual saved support-foot precision is still measured, not
  assumed or exempted from the existing2e-5 gate.
- Equipped review now samples the entire action everyquarter frame, including
  the altered withdrawal clock. Speed uses twice the maximum actual quarter-frame
  increment against the unchanged15deg half-frame guard, a conservative metric,
  not a claim that actual half-frame differences were directly measured.
- The R33 rejected actual audit is hash-bound and run through the same movement
  classifier. Its RED result is distinct from four synthetic classifier-negative
  cases and three actual native guard mutation checks. None certifies appearance.

## Reproduce

Run headless Blender5.2 with `build.py -- --pitch 12 --roll 15 --chamber-flex 65`
and an unused owned `--out` path.
Then run `audit_motion.py`, `audit_protection.py` and `regression.py` against the
saved `inspection_precloth.blend`. Each audit writes hash-bound JSON and reports
its actual scope. An overall equipped failure remains a failure even if the
movement subsection passes.

Render the whole121..193 action through `render.py`, the scoped wider-camera
wrapper of the R28 native-material body renderer. Compose with `media.py` and
the R27 whole-action sheet tool using the `_render_wide`, `_proof_wide` and
`_sheets_wide` paths. Inspect all
37 chronological phases in front/right/quarter/game/rear/left before running
`checkpoint.py --trial NAME --reviewed-six-sheets`. Garments remain hidden for
this joint review and require a fresh, separately reviewed bake.
