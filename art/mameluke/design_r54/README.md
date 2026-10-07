# R54: correct the inflated shape, not just its motion

Author, 2026-10-07: "Now it's just statically ballooned instead of ballooning.
That's just as bad." R53 is rejected. Contact-free stable shape did not answer
the visible fit complaint.

## Actual diagnosis

`inspect_body.py` renders the actual captured naked horse and both rejected
armor shapes at identical cameras/phases. The transferred Kenchoo upper-haunch
skin rises into a pronounced hip lump in the gallop. R51j follows that lump with
32 mm clearance. R53 holds a static swept support shape above it, making a
permanent inflated silhouette. Neither is an approved natural fit.

## Candidate method

`capture_weight_probe.py` changes only upper-croup skin weights on a disposable
scene. It smoothly transfers BackShoulder/BackLeg/BackUpperLeg influence to
Back, above the leg joint. There are 362 changed vertices. Every other horse
vertex has exactly the same evaluated position at the 32 captured gait phases;
the gait controls, hooves, lower legs, head, forward torso, rider and source
files are untouched. Some affected original skin moves by up to 211 mm. This
is an explicit horse deformation correction, not just a garment change or a
collision proxy substituted for the actual visible horse.

`fit_close.py` binds the supported armor to native horse triangles with a
10 mm normal clearance. Preserve its existing tangential layout rather than
collapsing corners to the same closest edge. Blend back to the exact original
cloth pin paths within five topology rings. No static union-of-stride envelope.

`contact_fit.py` locally fairs the supported mesh to remove inherited spikes,
then corrects supported vertices for triangle interiors using a 7 mm clearance.
The 35 mm guard rejects a larger contact correction. That guard is a diagnostic
bound, not visual approval. Fairing movement is recorded separately. Corrected
coordinates are in `native_physics_loop_r54.npz`; the intermediate uncorrected
fit is in `native_physics_loop_r54_trial.npz` and has early-stride contacts.

R6 front and all free R7 curtain vertices/pins remain exactly unchanged, so
there is no new cloth simulation or artificial quieting of the hanging skirt.
R12 trim is regenerated from its boundary. The original R13 attachment was
tested and rejected against the corrected horse: five late-stride samples had
contacts, up to 5.7 mm containment. `fit_tail.py` evaluates the actual native
Solidify surface and corrects only confirmed containment/crossings. Its largest
change is 9.46 mm. Clear original phases stay exact, and the leather arch is
entirely unchanged. Source topology, materials and thickness are retained.
`rejected_original_r13_contacts.json` retains the failed gate.

The triangle-transfer and nearest-projection tail trials were rejected; so was
the margin-only fitter, which moved clear native frames excessively. Those
recipes are retained as `rejected_tail_*`. Native evaluated witnesses replace
speculative blanket projection; do not raise a movement guard to conceal that
failure. `check_tail_native.py` independently reproduced the original native
zero early-stride contacts and late-stride defect. The final tail fitter uses
that evaluated geometry and the actual captured horse phases.
Original armor finishes, rider equipment, pose and lighting are preserved.

## Checks and review

`cached_shell_contacts.json` covers 64 integer/half-phase samples of the actual
baked topology with SIMPLE subdivision and the native fixed 4 mm outward
shell. These cached surface checks report zero intersections after local fit.
The independent `contact_audit.json` from `render.py` checks containment and
triangle crossings of all four rear assembly pieces plus the unchanged front
armor against the actual posed, visibly corrected horse. Its results must pass
before full review GIFs publish.

Do not treat those numerical checks as proof that the shape now looks natural.
Inspect native-material rear/side complete action sheets and close before/after
stills. Author review is pending. The existing hanging-cloth wrap seam remains
open. Other gaits and transitions must be treated consistently before export.
No game deployment, desktop control or game launch.

## Reproduce (headless)

From the shared repo root, use `art/varangian/gear/run_blender.ps1` and absolute
script paths in this folder. `capture_weight_probe.py` and `render.py` need
the shared uniform-scale humanoid reference scene as `-Blend`; fitting and
clay inspection use factory startup. Run in this order:

1. `inspect_body.py` (naked source evidence)
2. `capture_weight_probe.py` (original bind/weights and corrected body phases)
3. `fit_close.py`, then `contact_fit.py`
4. `export_tail_topology.py` (native topology and actual half-phase horse capture;
   use the reference `-Blend`); then `fit_tail.py`
5. `check_trial.py` (uses final fitted cache despite the historical helper name)
   and `render.py` (actual assembly gate and native complete action)
6. Run `compose.py` with the bundled Python/Pillow runtime.

All output data/media stay in `D:/CodexArt/shcde-mameluke-design/design_r54/`.
Previous rounds/source scenes remain unchanged. `case.json` records protected
inputs and the explicit scope of the weight trial. The body-weight application
in the final renderer toggles only the same 362 vertices for the before/after
comparison; it never changes the animation controls.

## Process correction

A contact pass and a zero local shape-change metric cannot certify a fitted
garment. Inspect its bare supporting body at matched cameras. If inherited
skinning deforms that body incorrectly, make any skin correction explicit and
verify unaffected anatomy. A fixed swept envelope naturally keeps the worst
bulge forever; it is unsuitable for a close-fitting articulated surface.

## Final candidate receipt

The completed native run produced 72 images. All five checked pieces report
zero native containment and triangle crossings at all 64 sampled phases.
Complete rear, side and game-camera stride sheets and the phase 8/25 matched
closeups were visually inspected. The support outline is lower and less domed.
The lowered panel exposes more of the forward rim/saddle overlap, which is
visually irregular in close views and remains for author review. This is not
a claim that the whole unit or every armor seam is finished.

Use `close_fit_*` review media. `review_receipt.json` records coverage and
remaining review. `backup_receipt.json` records the verified archive.
