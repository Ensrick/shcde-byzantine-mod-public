# Vanguard R127 — restore preferred top-row crosses

2026-10-09. **Two proposed source previews, no sprite export/install.**
Author: “The crosses are centered a bit high, and the images on them are small,
I think the ones in the top row were fine.” R126's new cross placement/scale is
rejected. Its immutable source, render receipts and gallery remain available.

This correction uses the **exact frozen R125 top-row** `cross_bs_gold.png` and
`four_discs_gold.png`; it does not try another smaller redraw. Their hashes and
original accepted donor sources are retained in `artwork_manifest.json`. The
lower vertical layout, original larger letters/discs and original cross widths
are restored. R126's boss removal, underlying leather patch, 3D team masks,
original-direction projection and all body/material/pose protections remain.

To preserve proportions, `adapter.projection()` reads the original donor board's
0.453249484 × 1.004599988 m bounds from R125's frozen geometry extraction. The
current face is 0.521019608 × 1.163746745 m. Scaling the whole original artwork
uniformly to the current height yields a width about 0.8% greater than the
current face; the shader uses that physical width instead of squeezing it.
Vertical position and scale remain the same as the preferred earlier top row.
The cross arms still clip to the real face; letters/discs retain one physical
scale. No body, rig, grip, source texture or historical asset is edited.

`adapter.py` wraps R126 using a distinct module name, avoiding circular imports.
The two replacement entries point directly to R125 textures. Other seven
patterns retain the exact R126 manifest entries and behavior. Boss policy and
excluded white Chi-Rho/diamonds/eight-point/duplicate aliases remain unchanged.

`review/two_cross_layout_review.png` shows the new direct shield views, then
matched old-top-row and restored boss-free equipped-body views. The recipe uses
the same approved R105 source, camera, lighting, team tint and scale. The receipt
records all nine boss/other-face-count cases, source geometry/rig/material/index
preservation, original Chi-Rho fit and the two actual uniform projections.
These are saved-pose checks, not complete-bank or live acceptance.

Reproduce headlessly with Blender 4.4 `--factory-startup -b -t 2
--python-exit-code 1 --python art/vanguard/appearance_r127/render.py`, then Python
`compose.py`. Outputs: `C:/CodexArtReviews/vanguard-r127`. CUDA required by the
review recipe. The rejected R126 sheet is preserved there as `rejected_r126.png`.
Author review of this small batch remains pending; no game write or desktop use.
