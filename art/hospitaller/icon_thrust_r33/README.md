# Straight Deep Thrust R33

Author rejection2026-10-15: "No, he doesn't need to flip his grip for an overhand
stab, he needs to stab straight and deep". R32 N a6c5f01f/33085f7643 is REJECTED
for that motion; its native scene, receipts, complete media and failed trials
remain unchanged. X-ORDERS-03 remains OPEN. No game/install/runtime/Downloads.

The R32 elbow-below-HAND target was an agent-invented constraint, not the user's
request. It selected a forearm-up/raised-fist orientation. Low/tucked elbow must
instead be assessed against the SHOULDER/torso, not impose that wrong sign.
Also withdraw the invented near-full28-degree contact bend and20-degree downward
blade target. They do not define the requested straight deep normal-grip thrust.

R33 preserves the original low windup in C and takes its normal fist's WORLD
orientation at141 as the stroke reference. Align the blade with a level forward
line without remounting the sword, changing fingers or reversing the palm.
The physical sword/fist binding remains fixed. This is not the same as freezing
the hand's world orientation: normal forearm pronation is animation, not a
reverse grip. A rigid world-hand/ray recipe is an unsuccessful diagnostic below,
not the promoted action.
Fit shoulder, humerus, calibrated elbow/forearm and bounded wrist as one chain,
with native fixed bone lengths and the unchanged original anatomical limits.
Keep the original body/step source as the first coordination reference; change
body preparation/drive only if required and explicitly measured, not secretly
replace the protected arm/fist with a library sword grip.

Source C0246d8ca preserves R11 gear and R16 native colours. Original Icon R94
body is locally AI-adapted Punch_Cross, not untouched fencing mocap. R33's explicit
normal-grip blade path replaces the failed arm-first target fitting. Numerical
feasibility, actual equipped surfaces and complete six-view motion are separate
checks; author approval, fresh cloth and full bank/export/game remain pending.

## Source-Phase Findings

The original hand bone differs8.647 degrees from its middle-metacarpal direction,
not90 degrees; the old anatomy basis is not silently replaced. Native original
ready reconstruction gives588 valid candidates and the original guard passes.
The first new low-hand target at141 was FRONT of the shoulder; the original low
windup is BEHIND it (hand Y0.374327, shoulder Y0.198063). That source preparation
was lost by the invented linear ready-to-chamber fit. Constant initial-idle palm
orientation and extra15/30-degree torso compensation trials fail129/131.25;
source/logs retained, no native scene promoted. Do not repeat that approach.

The action's actual normal141 palm had552 bounded reconstructions in the initial
diagnostic at its original
hand point. The corrected recipe keeps original preparation and body controls,
aligns the weapon slightly during137..141, then fits the drive only. The attempted
global native path search FAILED; disconnected valid poses are not a working
animation. These banks are diagnostic endpoint inputs only.
Withdrawal reverses the selected whole body/arm path, with an explicit source
clock; it does not refit the same targets into different elbows on the return.

The unchanged KayKit Knight CC0 original1H_Melee_Attack_Stab was rendered in
cases/hospitaller_normal_thrust_r33. Its six phase/five-view overview covers
preparation, extended stab and complete return: blade stays forward/level, no
overhand switch. It is a stylized qualitative source, not a direct rig transfer
or proportion/contact authority. Its published source hash60428e3a and actual
render receipt are recorded separately from the locally AI-adapted Icon source.

## Continuous Candidate Method

`continuous.py` preserves the original preparation through141 and fits one
continuous native shoulder/upper-arm/forearm/hand path to a low, extended forward
endpoint. Original native hinge coordinates are interpolated for elbow flexion
and forearm pronation; the other native joint rotations use quaternion SLERP.
Every quarter-frame is checked before saving. Whole-body withdrawal reverses
this exact authored path, not a separately refitted elbow solution. Original
fingers, physical weapon binding, native joint bounds, geometry, skin, materials
and other controls are protected. The right clavicle is an explicitly authored
control; no joint-limit relaxation is concealed in the fit.

This is a full-action PROPOSAL, not source approval or a mathematically exact
straight ray. The saved equipped audit records actual forward blade alignment,
handle/wrist arc, extension, contacts and recovery, including any failed strict
straight-line or foot checks. Native RGB review covers all37 phases in six
views. Fresh cloak/mantle, common-ready joins, variants/export/game remain OPEN.

T's generic native joint interpolation retains a large outward humerus arc.
U leads the humerus and delays elbow extension slightly, keeping the same normal
world palm path; actual native limits are checked from original C, not reset on
an expanded rig. W rotates the complete connected right arm about the forward
stroke axis at the shoulder socket, with a smooth30-degree peak. Forearm and
wrist raw controls/fingers are not changed by this tuck. Actual forward blade
alignment and forward travel are invariant under that common-axis rotation;
saved equipped measurements verify them separately. This moves the biceps,
elbow, forearm and fist together instead of twisting only the wrist.

Selected recipe: `continuous.py --cache .../body_r/banks.json` produces T;
`refine.py --warm .../body_t/inspection_precloth.blend` produces U;
`refine.py --tuck --warm .../body_u/inspection_precloth.blend` produces W.
Full source/candidate/recipe/media hashes and actual failed gate values are in
`checkpoint.json`. Remaining transient elbow flare/hand arc are disclosed;
this is not a claim of a perfect thrust or export readiness.

## Rejected Experiments

All owned trial logs remain in the ignored R33 review root, with hashes in the
checkpoint. No failed source was installed or promoted as an accepted action.

- A/B: invented front chamber and fixed initial-idle palm erased the useful low
  source preparation; native fits failed129/131.25.
- C/D/E/F/G: restored original windup, then rigid level hand line with frozen or
  isolated torso compensation; full drive failed146.25..147.25. Single-pose
  feasibility never established a complete path.
- H/I/J: fixed upper torso or larger palm-roll bank did not resolve the coupled
  body/arm workspace. Do not interpret physical grip preservation as a fixed
  world palm.
- K/L/M/N/O/P: replace global-X elbow filtering with torso-relative measurement,
  include bounded clavicle coordination and test hand-leading timing. Individual
  improvements did not make the whole rigid-line path continuous.
- Q/R: every sampled pose was feasible, but the complete graph still required
  a64-degree quarter-frame jump. Rejected. R's cached poses are only endpoint
  inputs for the different continuous method, not a valid source motion.
- S: missing mathutils Euler import; no candidate saved. S_b redundant endpoint
  search stopped after diagnosing identical zero-weight shoulder families.
  T deduplicates only identical native endpoint rotations before full-path tests.
- V: allowing a bounded upward blade pitch still leaves a77-degree native graph
  transition; no valid action saved or promoted.
- X: adaptive hard elbow-outward cap reduces flare but pushes the wrist far off
  the intended path. Not selected. W is the balanced body-review proposal.

Elbow flare must be measured relative to the moving torso, not a fixed world-X
axis. These are project guard/style checks, not universal clinical ROM claims.
The R32 below-HAND requirement stays withdrawn; do not reinstate it merely to
get an extension metric to pass.
