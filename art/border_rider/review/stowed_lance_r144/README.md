# R144 — stowed lance during bow fire

PROPOSED native 3D fitting for author review. Not exported or installed. This
does not close the failed R138 shooting/game-integration issue.

The author's report was: "The clipping of the spear on the back when firing
the bow is noticeable, the spear goes through the horse's body."

## Change and preserved source

The previous back-carried lance follows the turning torso. The actual R138
standing and moving sources reproduce its passage through the horse during
draw/recovery. A diagnostic axial slide needed nearly a metre to clear the horse
and was rejected visually; R144 does not use that shortcut.

This separate candidate carries the full 2.76m R143 lance behind the rider's
right shoulder, secured to the saddle by two small leather loops. The lance and
both loops follow the **actual saddle's absolute-key clock**, independently of
the rider's turn. Old lance/strap meshes are retained but camera-hidden in the
candidate. The original materials, UVs, horse, rider, fists, arms, shield, native
shooting curves, quiver, fitted bow case and existing cape are preserved. There
is no new cloth simulation or new gait/cloth approval in this fitting round.

R143's approved balanced riding source remains protected and unchanged. R144
does not replace it or claim its balance correction applies to every bow clip.

## Evidence and coverage

- `source_inventory.json`: exact failed sources, attachments and reproduced
  horse crossings. `fitting_search.json`: bounded read-only position/angle probe
  over all sixteen relative-aim sources. `rejected_fit_v2/` preserves the first
  saddle carry's arm crossing, original recipe and failed inspection/import logs.
- `fitting_manifest.json` and sixteen action receipts: complete four-second
  standing/moving shot candidates. Each checks 61 phases, original mesh/action
  data preservation, horse/rider/arms/quiver/shield/cape surface crossings, and
  separately timed native phases. The first B fit cleared matching shot phases
  but failed an independent moving-shot/horse pairing; `rejected_fit_b/` retains
  that exact failed manifest, recipe, audit and logs. The C revision moves only
  the three added carry parts after `independent_fitting_search.json` measures
  all sixteen shot envelopes. Finite samples are not continuous proof
  of every phase combination; surface tests do not alone certify appearance.
- `saved_audit.json`: all sixteen saved files and their saddle-clock bindings
  reopened. Four shown complete front/rear standing/moving actions additionally
  compare original geometry/curves, seven protected evaluated body poses and 61
  rigid-lance/support/cape samples. Deep audit is explicitly distinguished from
  the lighter binding reopen checks on the other twelve sources.
- `independent_pairing.json`: all sixteen saved sources, each with 24 saddle
  carry phases crossed against 61 independent upper shooting poses, including
  the original cape, plus 24x24 independent carry/horse checks per source.
  This is a sampled offline envelope, not installed/native
  clock or compositing acceptance.
- `render_manifest.json` and `layout_manifest.json`: full original-timing native
  current-material standing/moving aim0 and aim4 clips in two views, plus all
  eight aims per movement state and close fitting details. Grey backing and GIF
  layout do not change character geometry, pose, material or source pixels.

## Review

View `moving_aim_4_carry.gif` for the rear shot and horse motion,
`standing_aim_0_carry.gif` for standing fire, and `fitting_details.jpg` for the
two fastenings. Other complete action GIFs and eight-aim sheets are alongside.
The `_decoded.jpg` sheets sample the GIFs **after encoding**; review draw, release,
recovery and both turn directions rather than just their opening images.

## Future export contract — not implemented by this art change

The new lance and its two loops belong to the **horse/lower layer only during
bow equipment states**, and must be absent during spear-in-hand states. Do not
put them back in the independently turning upper layer, render them twice, or
override the source's animated arrow/equipment visibility. Their native clock
is the saddle clock. Current code changes neither the exporter nor game routing.

After source approval: update the independent-layer exporter and equipment
membership, repeat opposite-facing duplicate-pixel and independent aim/gait
pairing checks, then export all accepted coat/shield/facing combinations. Review
variant completeness, timing, masks, shadows and actual installed behavior under
the existing release gates. Ordered melee pursuit/contact and the prior double
rider remain separate open integration requirements.

## Reproduce without the desktop

Use headless Blender 4.4 with `art/varangian/gear/run_blender.ps1`. Resolve inputs
from R138's frozen `inputs.json` and R143's native receipt; each recipe verifies
their exact hashes. The current source is C: run `inspect_fitting.py`,
`fit_carry.py`, then reproduce the preserved B pairing failure with the archived
`rejected_fit_b/audit_pairing.py`. Run `probe_pairing_fit.py` and `refine_carry.py`,
then the current `audit_pairing.py`, `audit_saved.py`
and `render_preview.py`. The optional read-only `probe_fit.py` uses the canonical
lance library created by the fitting builder; its recorded search explains the
chosen parameters rather than being required to regenerate them. Run `compose_review.py`
with the configured Python/Pillow runtime. `_work` contains private generated
models and raw native frames; public review metadata/media are outside it.
The builder/refiner refuse to overwrite a completed candidate. The vectorized
read-only mesh extractor is checked against the original reader before use;
it changes neither saved geometry nor source files. Preserve any rejected
trial before changing its parameters; a failed audit blocks promotion.

The body and source weapon are human-authored assets with existing provenance;
this task does not introduce downloaded or generated textures or new licences.
Existing game assets are not redistributed by the public review files.
