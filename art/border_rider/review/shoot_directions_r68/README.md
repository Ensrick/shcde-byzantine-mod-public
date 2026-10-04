# Border Rider R68 — stationary horse, eight relative firing directions

Separate directional audition over the author-approved R67 forward shooting
cycle. Author review is pending. No game launch, sprite export or installation.
The horse heading remains fixed while the rider aims forward, forward right,
right, rear right, rear, rear left, left and forward left. This is not a completed
8 horse facings × 8 firing directions sprite bank, and does not test riding shots.

## Current method

Rotate the three connected spine segments around their actual heads, preserving
the seated pelvis, legs and horse. Refit both complete arms using the source's
calibrated elbow hinges and the actual palm targets. The old R61 copied-upper-mesh
rotation is not used: it cannot establish a connected waist or coherent arms.

Turn while the bow is raised; return toward neutral before the bow is lowered.
Local early-draw and recovery bow lifts keep the forearm-mounted shield clear of
the horse. These are translations of the entire bow/palm/nock/arrow block, not a
floating shield offset. All weapon relationships and the fixed-length string
recipe remain coherent. Rearward overreach is corrected with a small common
translation toward reachable shoulders; a silently clamped wrist is forbidden.
Right-wrist relaxation rotates the complete fist around its real palm and refits
the arm; the original finger geometry and local poses remain protected.

The 120-degree aggregate spine turn cap and 35-degree wrist check are local
candidate controls, not clinical anatomy certification. Inspect the actual
motion and shoulders, not only numeric passes. The underlying shot is the
procedural R67 action, not a newly acquired mounted motion donor. Its human
reference and source provenance are documented in R67's README. Private model
and texture files remain local and are not included in this review commit.

## Review evidence and boundaries

`review_receipt.json` freezes source dependencies, source geometry/material guards,
all 256 aim/phase checks and native PNG hashes. Each aim contains all 32 source
phases, including recovery and the loop join. When turn weight is exactly zero,
the eight poses are mathematically identical; the renderer copies that native
PNG and repeats its check evidence with an explicit reuse marker. It does not
generate intermediate frames. `media_receipt.json` binds the GIFs to the renders.
`verification_metrics.json` reports measured extrema without granting approval.

The complete 39-entry, 50 ms source playback table is retained (1.95 seconds).
The two grouped GIFs show four aims each. Full draw and per-direction phase sheets
provide static review. Horse and rider remain visible in the fixed camera.
Native sampled checks cover both real elbow sleeve regions against the padded
torso, a conservative closed torso envelope, shield crossings with bow, string,
arrow, upper garment and horse, fixed limb lengths, lower-body preservation,
real right-palm attachment and original fist coordinates. They do not certify
continuous full-body collisions or all possible equipment combinations.

The local contact checks pass, but turn/recovery timing is still a draft. The
retained native phase budget concentrates the largest rearward return: measured
world-space steps reach about 68 degrees at the upper spine and 91 degrees at one
upper arm. These are inter-frame motion steps, not joint-limit measurements.
Further timing/intermediate-pose work is needed before calling the directional
bank smooth or ready for export. This review exposes that motion rather than
slow the GIF or invent interpolated frames to conceal it.

Still pending: author review and turn/recovery timing, mantle integration, moving shots, transitions,
all horse-facing combinations, six coat/shield selections, native sprite scale,
team-mask export and game deployment. The approved R67 record remains intact.

## Reproduce headlessly

From the repository root, use the existing Blender 4.4 wrapper and canonical
uniform-scale source scene. Render and check in the same assembly:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shoot_directions_r68.py `
  -Tag br_r68_full_render -TimeoutSec 1800

& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/compose_shoot_directions_r68.py

& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/verify_shoot_directions_r68.py
```

The wrapper starts hidden at BelowNormal priority with two threads; during the
shared-machine audition this single job was raised to Normal priority, still
with two threads, after it was starved by other simultaneous art jobs. No other
chat's process was changed. Raw native PNGs and rejected exploratory probes are
ignored; keep them locally to reproduce and inspect the full review.
