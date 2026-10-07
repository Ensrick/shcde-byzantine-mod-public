# Sentinel shield paint finishes R63

Approved in 3D by the author's "Excellent." on 2026-10-07; see `approval.json`
and the complete selected registry in `../team_palette_r64/APPROVED_PATTERNS.json`.

Author, 2026-10-07: "make the flower and diamonds white like the moon one."
Follow-up: "make the gold crosses paler like the Chi Rho, less yellow, more gold".

Color-only candidates: flower and its painted border plus the twelve diamonds
use the approved crescent/star white, `#ecebdc`. Both cross designs (bars, rings,
four Bs/four discs) use `#f1be6a`, sampled as the median motif-interior RGB of
the author's original Chi-Rho sign. Chi-Rho, crescent/star and eight-point star
remain the approved sources. All seven designs retain their approved layouts.

`prepare.py` recolors the existing native vector layers. Polygon coordinates
and the resulting raster alpha are asserted exactly unchanged. Petal outlines
and the steel shield rim remain present. `build.py` opens each exact approved
source and replaces only its artwork texture, packs the image, saves a separate
native candidate and reopens it. Geometry, topology, UVs, weights, face material
indices and local pose fingerprints must match the source.

`render.py` and `compose.py` reuse the frozen R62 body, belt axe, pose, camera,
lighting and team-tint recipe. Thirty Cycles stills cover all seven patterns
in red/blue, with close shield/rear three-quarter views plus the front body.
The before/after sheet uses the exact prior R62 frames for the four changed
designs. These are 3D reviews, not installed game-palette/mask acceptance.

Reproduce: Python `prepare.py`; Blender 4.4 headless `-b -t 2
--python-exit-code 1 --python build.py --`, then the same command with
`render.py`; Python `compose.py`.

Native candidates and images: `D:/CodexArtReviews/sentinel_shields_finish_r63/`.
`candidate_inventory.json` overlays four proposed color variants on three
unchanged approved patterns; it does not overwrite historical approval hashes.
The inventory preserves its original pre-verdict state. No motion, sprite, spawn-selector or
installation changes; the staged dig/fill-placeholder export plan remains.
