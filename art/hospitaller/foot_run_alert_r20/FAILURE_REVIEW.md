# R20 Trial Record

Scope: two new equipped animations, not a correction to the approved R19 walk.
No runtime, sprite export, installation, game launch or desktop interaction.

## Setup Failures

- Original donor render request used a Temp output directory. Workbench rejected
  it before Blender because outputs must be under art/reference_workflow. Retried
  with fresh R20 donor cases there; original full source media rendered normally.
- Alert A stopped before opening a scene: `from build import foot_selection`
  resolved the cached rest_arm_tuck_r10 module, not the walk helper. B uses an
  explicit file-spec import under a unique module name. The failed log remains
  at the R20 Temp root; no scene was changed by A.

ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md were read before corrections.
Checks are self-review and scoped native measurements, not author acceptance,
universal anatomical limits or guaranteed continuous collision clearance.

## Sprint A: Rejected Before Cloth

Saved body audit reproduced blade minima -0.731, boot minimum -0.100 and
maximum half-frame rotation89.89deg. Exact mounts/loop and source assets passed;
those passes did not establish safe movement. The low original sword carry is
unsuitable for the sprint's forward lean. The walk adapter's per-frame leg
refit also does not preserve a stable sprint knee/ankle path. Scene, audit,
log and bare pilot media are retained at the R20 Temp root, not overwritten.

B keeps the original fist and wrist, flexes the native right elbow60deg to
raise the sword, and preserves the rest-aware full donor lower-chain rotations.
One coupled vertical pelvis support shift accounts for boot proportions; no
leg IK refit, limb stretch, locked ankle or joint-limit expansion. Donor transfer
and new keys are sampled at half frames. B must pass the unchanged saved-body,
equipment, minimum-sole and continuity gates before any cloth review.

## Distinguish Carry Rotation From Quaternion Magnitude

Alert B's first audit rejected its intentionally authored right forearm on raw
component equality: the native key writer's compatibility operation normalized
the new quaternion. The bounded saved-scene diagnostic measured expected
[0.912793875, 0.000001036, 0.000000780, -0.408421159] versus actual
[0.912814260, 0.000001036, 0.000000780, -0.408430278], equal orientation and
unchanged local location/scale. The audit now compares normalized components
within1e-6 for this newly authored right-forearm carry only. All original fists,
digits, wrist and left forearm still require exact raw-channel equality. Native
limits/hinge and the real mutation/rollback checks are unchanged. The old failed
audit and new diagnostic remain distinct evidence; no scene changed for this fix.

Sprint B also stopped before opening a scene because a substitution marker
matched two `range(PERIOD+1)` sites. C uses the distinct adapter-call marker;
both transfer and sampling remain deliberately half-frame, with exact guards.

Sprint C then exposed the retarget helper's integer-only frame API before any
new body keys: it calls Scene.frame_set directly. D leaves that source retarget
on integer frames and samples its saved adapter at half frames through the
fractional-aware native frame helper. New body keys/support and the final audit
are still half-frame. C's log is retained; no altered limits or weakened audit.

## Sprint D: Source Speed And Equipment Mismatch

The saved A diagnostic locates89.89deg half-frame jump on LeftFoot at127.
D's unchanged donor lower-chain transfer clears the boot floor (.012) but still
has33.94deg RightLeg change and blade/guard/raised-leg crossings. Original
untouched source inspection independently measures42.66deg half-frame calf_r
at source12: source quality, not only retargeting, needs assessment. No cloth
was promoted on D, and its full body/media/diagnostics are preserved.

Three bounded whole-arm carry trials at seven equipped phases each clear actual
sword/body/helmet/shield and forearm/torso contacts. E uses the smallest tested
correction: right upper pitch-15deg/outward6deg, native elbow72deg, exact original
wrist/fist/socket. E retains every source pose in order but maps the complete
20-frame sprint to30 target frames using whole lower-chain angular progress
plus a time floor. This is a1-second heavy-unit stride, not the original0.667s
tempo. Native continuity/ground/equipment gates are unchanged; original source,
timing map, complete equipped review and pending runtime cadence stay explicit.

## Fresh Cloth Seeds: Rejected A Trials

Alert cloth A exited1 at the native producer assertion; it did not emit a frozen
receipt and is not consumable. Its original log has an unlabelled assertion,
so the exact failed predicate is not established. New trials log the role,
sample, bounds and finite state before rejecting raw coordinates. No quality,
finite/bounds requirement or freeze verification is weakened.

Sprint cloth A finished and its absolute-clock B copy verifies raw playback,
but the opened clothed pilot shows shoulder bunching and uneven panel lift;
its cycle seam deltas reach2.89 local units. It is rejected visually, despite
cache verification. Both scenes, receipts and pilot media are preserved.

Separate closed-producer alert seed probes reproduce54 mantle/helmet triangle
crossings when a standing seed is placed over the lowered ready body. Mapping
only the new initial garment through standing-to-current Spine2 reduces this
to9; body counts remain nonzero and are not a clear-contact verdict. The next
trial applies that initial torso-frame transform and fits near-helmet seed
vertices before simulation. This is a rest-shape correction, not postprojection,
filtering of simulated output, a changed body action or author acceptance.

## Catch Wrapper: Exit0 Was Not A Test

The initial R20 catch wrapper executed a module under r20_catch, whose main
guard consequently did not call the check. Processes exited0 without reports.
This was a wrapper defect, not cloak/weapon clearance. The premature user update
was explicitly corrected. Preserve the failed wrapper and logs at the Temp
root. The corrected wrapper calls the production main function explicitly;
delivery now requires a candidate-bound81-phase report with clear=true in
addition to the native producer result. Missing reports fail record preparation.
