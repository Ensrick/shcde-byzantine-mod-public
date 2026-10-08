# Cape Climb Failure R31

Issue X-ORDERS-01 remains OPEN. Self-review: Sol (ChatGPT Codex), 2026-10-07.
No independent review claimed. No installation or game operation occurred.

Author: "From the moment he starts getting up his cape is messed up".
Rejected R30 F commit fb6bd9e0; scene SHA256
`14e32d1b8bcd6ca85cf1db452f0d7b1a79cc8b83e8668bd9f283894c336d8234`,
native samples SHA256
`88beafa700d7e8d15e50cf280f612377897c1ff9bf7fd0daa067be4b20ea3507`.
R30 manifest/media are preserved, never relabelled as approved.

## Contract

| Requirement | Acceptance evidence |
|---|---|
| Cape hangs, follows the lift and does not crumple or tear through itself | Native and detailed geometry around climb onset, complete rear/side playback |
| Neckline stays attached; lower fabric remains free | Sewn-edge error and zero lower goal weights |
| Body, hands, horse, weapons/shield and materials unchanged | Fresh source preservation and half-frame poses |
| Deterministic simulation playback | Saved native/display correspondence; no live render physics |
| No progression on a failed visual | Author verdict pending, no export/install/dismount |

## Observed / Hypotheses

P1 observed: decoded rear views already show strong folds/cloth-layer
intersections at rest; these are pulled upward during climb. R30's lower
panel does hang farther than R29, but that did not make its motion usable.
The agent's qualified proposal still missed the severity of the early failure.

Reproduced settings: free lower points, actual equipped collision copies,
original inherited mass/stiffness/drag, constant headwind. These preservation
properties are not cloth-quality checks. Native versus detail transport,
rest pattern, self-distance and contact sources require renewed inspection.

Hypothesis, not finding: inherited material/drag may be unsuitable; installed
Blender Cotton is a documented diagnostic baseline, not calibrated garment
physics. Icon Bearer R85 notes guide inspection, not proof for this model.
Do not change collider geometry solely because another model needed a proxy.

Next: read-only native/detail/rest/self-contact probes on the exact rejected
source; preserve RED evidence before a bounded candidate and focused renders.

## Native Baseline RED

Read-only rejected source probe reproduces 226 non-shared native triangle
self-crossings at frame1, all in upper rows0-15, and maximum edge ratio11.485
relative to the source rest pattern. The unchanged rest pattern has zero
self-crossings. All ten sampled phases retain126-226 native pairs. This
failure already exists in the coarse native mesh; detailed transport is not
its sole origin. Self distance1.5mm is smaller than the8.217mm minimum
non-face-neighbor rest separation; a too-large self margin is not established.

Native Cotton control A changes only the material coefficients, with higher
original24 quality retained and bending damping explicitly.5. Actual body,
equipment, mantle,8mm object margin,1.5mm self margin and headwind are retained.
It is a solver diagnostic, not a calibrated mass/cloth preset. No material
look/texture change. The installed preset SHA256 is
`e62df6784826fe8e215ecd8c2c8bf3e6479cd855feef5dadcf304995923b8abe`.
Initial probe attempts failed only report serialization (RNA Vector, then a
string property without is_array); no scene or failed media were modified.

## Material Control Still RED

A scene `f37b3dde21e635752faeb8fac18fb6d2aaa8aa792d64255a2d03be66af2b7062`,
raw `3ca34fc82cbb0f5547d939c8531b25b456dc58f13d0d0401a96a124dd54589aa`.
Its initial21 native self pairs and maximum edge ratio7.08 still fail the
starting-shape regression (zero crossings, ratio below2); during climb49
there are131 native pairs and469 detailed outer pairs. No usable-cloth claim,
full GIF or author delivery. Preserve its complete native simulation.

The actual contact probe locates rest/body crossings only in upper rows0-3
and rest/mantle crossings only in rows0-4 at frame1. At28, the rigid rest
pattern is clear but the simulated seam still crosses the mantle. Worst
stretched edges are in the first soft rows. This establishes an unresolved
starting attachment/layer conflict, not a numerical quality or wind cure.

B tests a bounded five-row sewn yoke at the existing mantle/cape overlap,
with those fixed vertices excluded from collision response. Original moving
yoke coordinates are retained. One soft transition row follows;1107 lower
points remain genuinely free. This is an attachment-design hypothesis, not
permission to pin the entire cape or waive its visible lower intersections.
Body/equipment/mantle and all original actions remain unchanged. Both
native/detail shape and actual rendered contact review remain required.

B clears the starting coarse regression (zero self pairs, edge ratio1.025),
and remains coarse-clear through49. It still fails the whole action: at61,
541 native/1647 detailed pairs and edge ratio6.51. No full review GIF or
usable-cloth claim. This isolates a later climb breakdown, not completion.
Inspect actual actor/self contacts around49-67 before another change; do not
promote the endpoint/initial regression into a whole-action pass.

## Lift Contact RED

B's focused production renders49/61/67 in left and rear-left views confirm
that the cape gathers upward during61, then flips above the shoulders at67.
At61 the unmodified rest pattern crosses the actual rider body in rows6-23;
the simulated cloth crosses it in rows9-11 and16-20. Mantle contact also
spreads into free rows8-11. By67 there are723 native self pairs and the hem
is22.8mm above the collar. The sampled event does not implicate the saddle,
horse or scabbard. Those contacts were absent in these focused probes.

The installed Blender5.2 RNA and upstream collision implementation were
inspected. Collider `use_normal` overrides the contact response direction;
the original equipped proxies enable it without backface culling. This is
a possible response-direction problem, not a demonstrated cause. Control C
uses fresh copies of the exact equipped collision surfaces with
`use_normal=False`; original objects, normals, shape keys, poses and the
B sewn-yoke settings remain unchanged. No geometry inflation or arm edits.

Source: [Blender5.2 collision implementation](https://raw.githubusercontent.com/blender/blender/blender-v5.2-release/source/blender/blenkernel/intern/collision.cc).
Also note: impulse clamps reject over-threshold responses rather than
scaling them down, so they are not an automatic nonpenetrating fix. The
inner collision thickness is documented for soft bodies, not cloth. Cloth
collision exclusion groups exclude triangles only when all their vertices
are members; do not describe them as per-vertex guarantees.

## Contact Direction Control

C scene `3cb57db9fc883cbff3d2ccd6b057199d86dacaba7add9aff785eaf449587bdfb`,
raw `b1c65648c24f11f9d7903c67a0e5b89549be5451152f8ce1d53e936e963f3c83`,
recipe `90ca1afecd415b4c9fb40a7755c81f86b6b7e15db85746685362ba4b317e1a2e`.
It removes the catastrophic lift collapse in the focused probes and
production rear-left/left49/61/67 images: zero native self pairs at61,
maximum edge ratio1.18 rather than6.51. The simulated cloth no longer crosses
the body in those phases. Remaining mantle contacts stay at the sewn overlap.
This is a controlled response-direction improvement, not complete approval.

C still has small native crossings at67/103/144 and detailed residual pairs.
Its duplicated mantle collision copy was accidentally left render-visible;
it has identical geometry but must be hidden in the next build. Preserve C,
do not deliver it. D keeps its response change and tests self collision of
the sewn upper yoke (object contact exclusions remain), to prevent lower
cloth passing through the pinned cloth. All copied collision surfaces are
render-hidden. No material/pose/wind change from C. Full action and fresh
asset/pixel checks are required before author delivery.

## D Whole-Action Regression

D scene `736fccd430a4316f89f9279d0946f4064371464e36e54816cf23fb5d33a858f2`,
raw `388beda119c03ec911b470e0f065e7d29769c4c8221385b9ad1e8cadfbda2133`,
recipe `3edc594794bdf4eac001f2fc40ee26fa1d0704db89c23363a407cd2a06ca31db`.
The complete144-frame native probe keeps the hem at least.400m below the
collar. No explosion is hidden by a later/initial-only sample. It is not
intersection-free:31 native crossing phases, maximum26 pairs; maximum
edge ratio2.251 and maximum299 detailed outer pairs. At focused61/67 there
are no body crossings in the simulated cloth, unlike the rigid rest pattern.
Starting body/mantle intersections are retained at the sewn underlap.

The fresh saved-source audit preserves242 original meshes,106 actions,
78 bones and287 half-frame rider/equipment poses. Native/display error is
below1.775 micrometres, collar error below.123 micrometres, copied collider
geometry error zero. Final live physics disabled. The61-phase detailed
contact audit still reports crossings in45 phases, including unclassified
sewn underlaps and unchanged mantle/arm contacts. These are disclosed,
not a global clearance certificate or author acceptance.
