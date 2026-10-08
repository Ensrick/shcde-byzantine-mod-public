# Rejected Vanguard arm correction, R111

Author, 2026-10-07: "Exact same issue with the arm". Prior request remains:
outward, natural throwing elbow, quicker arm lowering and a wider supporting
backstep. All are still subject to complete-action review.

Failed baseline: R110 art commit f7fb915d, scene SHA256
b9bc1a73baae2066fc6252f6dce75512b051e6d96621ff01611a978e18631762.
Its scene, material frames, GIFs and numerical receipts are frozen. No native
export or installation occurred; there is no live session/log for this change.

## Audit and reproduction

- Observed author failure: the arm still has the same visible problem.
- Reproduced geometric limitation: at loaded frames30..58, the elbow sits
  176..194mm **ahead** of its shoulder, despite the outward-gain check passing.
  At release58, elbow flexion remains86deg and the wrist is only127mm ahead of
  the shoulder. The retained palm target prevented a real forward extension.
- Existing gate gap: lateral elbow displacement and zero hinge mismatch do not
  check where the elbow bend plane faces or whether the throwing arm extends.
  Limiting deviation relative to an already rejected arm also protected its flaw.
- Human reference: original Quaternius UAL2 CC0 OverhandThrow, unmodified source
  SHA2568cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8,
  inspected fixed-view overview in reference_workflow/cases/vanguard-javelin-r74-donor.
  Its cocked elbow is lateral/back and its complete throw extends forward. It
  has no shield/shaft and is a qualitative body reference, not a grip source.

## Bounded correction / acceptance

Keep R110 body, wider step, shield/spare grip, fingers, mesh/materials and timing.
Refit the entire right chain, permitting its palm trajectory to change because
the retained trajectory is the identified constraint. Keep the existing actual
hand-to-shaft mount. Prepare with elbow outside/back, extend forward through
release, then lower/recover without shoulder or forearm roll flips. Rebase the
preview projectile onto the new release socket; preserve release/hide events.

Reopen and measure the saved whole action, protected channels, attachments,
between-key continuity, contact and elbow-plane/extension landmarks. Compare
baseline and candidate using the same checks and fixed production cameras.
These local kinematic tests do not establish universal human ROM or approval.
Sol self-review, not independent review. Author verdict remains required.

## Rejected local trials and tool corrections

`rejected_uncalibrated_twist_target.json`: the original helper's geometric axial
zero is not this rig's neutral forearm frame. Raw human donor measurements
(`donor_profile.json`) have a stable71.07..71.18deg offset in that convention.
The trial interval remains75deg either side of that calibrated neutral, rather
than75deg either side of arbitrary solver zero. This is a rig convention and
artist profile, not clinical validation; no production/native guards changed.

`rejected_held_shaft_followthrough.json` / `rejected_high_forward_held_target.json`:
the protected power-grip mount cannot produce an almost shaft-parallel forearm
at release within the retained25deg wrist bound. Rather than widening that bound,
the held path rejoins the protected release palm position, with a refitted
elbow. Real forward extension follows release, when a bare hand no longer has
to satisfy a fictitious held-shaft orientation. Fingers and mount stay unchanged.

`rejected_branch_checks.json`: the first complete trial passed the new position
contract but failed continuity (78.77deg per eighth frame) and hinge orientation
(79.06deg). Its frozen scene is `vanguard_javelin_throw_r111_rejected_branch_trial.blend`
in the external work folder, SHA256
cc0a23905b6a6ada457679146c736c215b9d48350c3fd632d1ec6eba9dcebe79.
A requested free-hand target exceeded fixed arm reach, collapsing the elbow
circle to zero; normalizing a near-zero cross product manufactured shoulder
orientation flips. The correction keeps an8deg soft elbow and computes the
bend plane from the pole/reach direction. Entry also now starts from the actual
source chain, fades its elbow guide, and refuses >6deg whole-arm steps per
quarter frame. The saved intermediate-pose regression catches this failure.

A Blender key-removal error also stopped a save. Removing items from a cached
list invalidated later key references; delete live key indices in reverse order.
Solved motion is now checkpointed before saving to avoid repeating a costly
arm fit for a serialization-only failure.
