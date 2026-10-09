# Rest-idle loop check: preserve the body-driven attachment

State: PROPOSED. This is a self-audit by Sol, 2026-10-08; author review pending.
The source's rest stance and motion are already approved. Body, fists, weapon,
original materials/meshes/rig/actions and the R11-approved third attack are protected.

Native idle_v1 completed840 steps with no reported surface crossings. Reopening
checks361 half frames, actual2mm displayed cape thickness and semantic original
asset/action preservation. Body comparison error is1.377micrometres, not zero.
Native cape endpoints differ0.740mm; maximum native step2.393mm.

## Rejected operation and diagnosis

The unchanged attack `close_attack_loop.py` rejected this idle before saving a
candidate: positions closed exactly, but global finite endpoint velocities
differed1.137mm/frame. The failed script is archived in external loop_v1; its
log is retained. The original source, native archive and accepted attack remain
unchanged. A separate saved candidate was not produced by that rejected operation.

Actual raw observations reproduce a1.137mm/frame discrepancy at the pinned
attachment itself, even though its endpoint positions coincide exactly. The
free cape's maximum global discrepancy is1.166mm/frame. Native adjacent velocity
changes near the endpoints reach2.462mm/frame. These are differences between
sampled increments, not proof of a broken anatomical pose or the source curve's
continuous tangent. Cloth is driven by the approved moving chest attachment.

The attack helper leaves pins untouched while correcting free vertices, then
requires global finite endpoint velocities to coincide everywhere. That
requirement cannot hold here with the preserved pin driver. Its gate is left
intact; this is not permission to relax its tolerance or edit the body.

## Narrow idle-specific proposal

Use `close_position_loop.py`: add only the0.740mm endpoint position difference
over the final0.6seconds with a quintic taper. Keep every pin and all preceding
native samples unchanged. This avoids the larger corrective excursion from
forcing free-cape endpoint velocity to match a different attachment increment.
The operation must reject position discrepancies above2mm in this specific
quiet-idle case. Saved/reopened full contact and preservation checks remain
mandatory. Its finite loop-boundary velocity change must not exceed the native
maximum internal change, and step size may not grow beyond the small2% case gate.

This is explicitly a derived position loop, **not C1 or exact global-velocity
closure**, and not untouched native physics output. Continuous-time collision,
universal anatomical limits and unrelated actions are outside its scope.

| Requirement | Evidence / acceptance |
|---|---|
| Preserve approved body and pins | Source semantic/body comparison; exact unchanged pin sample array |
| Close position gap without a new spike | Endpoint position, native-relative step and velocity-change measurements |
| Keep the cloak clear and connected | Reopened361-sample thick cape/body audit, actual sewn-edge and bridge tests |
| Preserve appearance | Actual atlas Cycles multi-angle complete review |
| Author approves the resulting idle | Pending; do not infer from numeric gates |

No installed version changes. Rollback is the untouched approved rest source or
raw native_v1 candidate. No game's code, cache, runtime identity or live session
is involved. The first inline approval-record command also failed on shell
quoting before writing; the committed literal approval receipt avoids that route.
