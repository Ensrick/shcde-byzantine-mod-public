# R149 fitted shoulder/back carry correction

Author rejected R148: lance is too high and floats away from the back.
Preserve its scenes, recipes, audits and previews as failed source-review evidence.
R147's invisible-lance bow bank remains the fallback. No installation or sprites.

Restore the earlier direction: the full lance is supported directly behind the
left shoulder, continues down alongside the horse, and turns diagonally over the
back with the rider. R149 changes only the added lance/support fitting.
Original rider, horse, fists, bow, shield, cloth, shot timing and materials stay
protected. Identify actual visible shoulder/back surfaces rather than using a
chest-based offset and a long connector to avoid intersections.

Acceptance checks: low upper projection, close support contact, rigid full-length
lance, supported-looking placement in multiple native views, complete motion
without rider/horse/bow/shield intersections. Numeric clearance is separate from
the author's verdict. Physics is an optional method, not an implemented claim.

## Current correction and preserved failed trials

R149I is a separate **forward stationary-shot fitting trial**, with a 2.76m
intact lance supported at the actual visible left back/shoulder garment surface.
The shaft centre is 35mm from that surface; a short leather tab and collar
connect it to the garment. There is no long stand-off bracket. The lower end
extends across the back towards the horse's right flank. The lance follows the
measured rigid torso rotation, rather than the normal of a small fluttering
cloth face. A 2.5-degree eased additional lean during recovery is proposed to
clear the moving horse. This is fitted motion with intersection checks, **not
a physics simulation**.

Only `trial_i/fitting_manifest.json` is the latest proposed fitting input.
The root `fitting_manifest.json` is failed trial B, **not an approved input**.
The reopened `trial_i/saved_audit.json` and final `review_manifest.json` record
the actual result; no coarse audition is complete-motion acceptance.

- Tangent-only B passed wider-spaced samples but failed at 18 whole/half-frame
  intersections during recovery. Its saved source/audit remain unchanged.
- Rear-shot C/E found individually clear poses but no smooth periodic route
  within the motion bound. No rear scene is cleared by these results.
- F was stopped before completion: its chosen fitting routed the lower end
  to the wrong flank. Its log is retained; there is no finished F source.
- Direct G corrected the side, contact and height, but its lower shaft crossed
  the horse at 788.5,789,789.5 and790. Raising it through the same collar (H)
  did not remove those crossings. Both complete reopened audits remain RED.
- `recovery_probe_i.json` reproduces G's four failures and tests the proposed
  small lean at 39 actual native recovery poses. I still requires the complete
  reopened action audit and native visual review; the probe alone is not a pass.

The original 209 mesh datasets (including fingers, all captured body/cloth
poses, UVs and materials) and 35 action curves are protected by the receipts.
No original character pose is re-authored to make the weapon fit.

## Reproduction

Use headless Blender4.4. Inputs are the exact R147 forward-shot source, R144
canonical-lance library, and R146 measured torso/canonical geometry caches.
Their paths and hashes are recorded in the source and review manifests. These
ignored local assets must be available; a repository-only copy cannot invent
them. `body_frame.py` and `probe_carry.py` in R146 document cache preparation.

Set `R149_BUILD_LABEL=i` in the shell that runs the owned `run_local.ps1` helper,
then run `build_dense.py`, `audit_dense.py`, and (only after a passing saved
audit) `render.py`, using a fresh log tag for each. Run `compose.py` with the
same label using Python/Pillow. The saved candidate/manifest must not already
exist: preserve trial inputs and use a separate trial for a new correction.
Do not overwrite a failed audit or promote it by changing a pass flag.

The absolute half-frame guide keys use twice the existing source clock. Native
Blender4.4 key spacing was measured in `probe_key_clock.py`: its accumulated
float error is below0.006 clock units, or0.0003 animation frame. The original
clock is untouched. Reopened world-geometry seating still has its original
1.5mm tolerance; this timing measurement does not weaken clearance checks.

## Remaining scope

Author source verdict, rear shots and all other action/aim states remain OPEN.
The standing-source check does not certify an independently timed moving horse,
aim/state joins, other horse/shield variants, eight camera facings, native
upper/lower sprite layers, export or installation. R147's invisible-lance bank
remains untouched as the fallback. No runtime, sprites, game install, Steam
launch or desktop changes were made.
