# R132 target reach incident

Isolated art prototype; nothing installed or exported. R130/R131 remain intact.
Expected: connected seated reach, bow stow, spear take and recovery without
changing finger shape, limb length or the approved saddle case.

Trial A stopped at 0.933333 seconds: no guarded left-arm fit. Frozen recipe is
`_work/failed_fit_A_source.py`; its failed diagnostic is `_work/failed_fit_A.json`.
The reach test refused before creating a candidate scene. The prior case scene
has no continuous weapon change and cannot establish transition feasibility.

Observed: a lateral lean alone does not move the shoulder far enough aft toward
the low case. Hypothesis: a coordinated seated turn and backward reach can make
the target reachable. Next: measure whole-torso reach candidates with unchanged
arm lengths and limits, then inspect complete equipped motion. No limit widening.
The local calibrated arm limits are art guards, not universal medical limits.

Self-review: read ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md after the
failure. No deployment, user verdict or complete collision certification claimed.

## Subsequent bounded probes and assembly audit

Private failed source/diagnostic pairs B--G and K remain frozen in `_work`.
B reached the case but attempted recovery from the nominal, unrolled hand
frame instead of the actual fitted release frame; recovery now starts from that
actual frame. C--F showed that the original low spear pickup point and direct
weapon quaternion interpolation were unsuitable. Measured shaft positions found
an accessible pickup 20 cm higher, and the delivery uses a hand trajectory with
the spear following its grip. G folded the elbow too tightly near the shoulder;
the trajectory was changed to go around and below the right shoulder.

The first outfit bind failed the neutral-surface check by 0.3768 m. Evaluated
copies retained unnamed numeric deform weights; they now clear those layers
before assigning the original source weights via explicit `display_index`.
The same neutral check is now green at 1.20 micrometres. The failed bind recipe
is retained as `_work/failed_bind_source.py` and its wrapper log remains local.

A visible stray bowstring revealed that its old visibility was driven, rather
than keyed in its object action. Hiding only initially visible objects, or only
their visibility keyframes, was insufficient. All old render surfaces are now
hidden and their hide-render drivers removed in the separate candidate only.
The corrected assembly has zero legacy visibility leaks over 169 reopened
integer/half-frame samples; source scenes are unchanged.

I/J motion diagnostics exposed a 92.25-degree grip snap / rapid pole-branch
turns. The right palm now prepares during the reach instead of switching modes
at contact, and the delivery uses an outward guide. L completes the full action
with the original guards but still has a 28.93-degree late recovery step; this
is explicitly a **remaining defect**, not a successful smoothness claim. It stays
uninstalled and is shown only as a first motion draft. Fresh cloak physics,
equipment surface clearance and author verdict remain open.

Process lesson: validate every old visibility driver on the new timeline, bind
cached outfit pieces from explicit source indices/weights, measure temporal
rotation steps in addition to static joint bounds, and never treat a guarded
whole-action fit as proof of convincing motion. Review was a self-audit by Sol.
