# Native team-color calibration R3

Source correction and reusable standard requested by the author, 2026-10-11.
See [UNIT_COLOR_STANDARD.md](../../UNIT_COLOR_STANDARD.md) and
[FAILURE_REVIEW.md](FAILURE_REVIEW.md). **Source candidate, author verdict
pending; no full sprite export, runtime activation or game installation.**

Outputs live in `C:/CodexArtReviews/team_color_standard_r3`:

- `before_after.png`: matched red/blue/yellow source changes, five unit/shapes.
- `native_reference_all_colors.png`: current stock Archer/Spearman and all
  corrected models, every displayed team color, enlarged without smoothing.
- `native_facings.png`: all eight directions for the preserved source poses,
  red/gold and yellow/white, eighty equipped views.
- `Hoplite_all_colors.png`, `Sentinel_all_colors.png`,
  `Vanguard_kite_all_colors.png`, `Vanguard_triangular_all_colors.png`,
  `Icon_Bearer_all_colors.png`: close views and equipped native projections.
- `current_native`: fresh read-only extraction of sixteen current game
  sprites and their masks, unchanged native asset hash, pixel-exact prior pairs.
- `pilot1` through `pilot4`: preserved calibration trials, source snapshots,
  logs and rejected gates. Final selection is Sentinel pilot4, Icon Bearer
  pilot3, Hoplite/Vanguard pilot1, pinned by `compose.py`.

The adapters edit named shader branches in memory after the existing appearance
provider. They do not save over source scenes, alter mesh/UV/weights/poses,
change native palette values or grade final atlases. Sentinel explicitly
initializes the actual shared sprite rig; its saved visible lights already
match that rig, as recorded in `pilot3/Sentinel_lighting.json`. Vanguard
source paint keeps texture grain but no longer darkens opaque artwork by the
full underlying leather value. Both shield shapes are shown toward the same
native key light at the same orthographic scale.

The Sentinel field blends 45% original shading with 55% neutral ambient at
linear .30, field albedo .18. The existing artwork-excluding signal scopes
this source-only blend to paint. A plain .42 albedo trial overshot the
eight-facing brightness guide; pilot4 retains shading with a smaller swing.

Hoplite and Sentinel edits affect their shield team field. Icon Bearer garment
and banner gains are separate. Vanguard shield fields use full native tint
strength; its body materials stay with their owner. Gold/white artwork,
equipment metal, ordinary white patterns and source animations retain their
semantic separation. These review routes use Chi-Rho and the current eagle;
full pattern/action bank export awaits the source verdict.

`reference.json` contains current-stock measurements and hashes.
`native_extraction.json` records current asset provenance. `visual_checks.json`
pins all five eight-color sheets and matched input/output images. `checks.json`
contains actual region coverage, before/after direction, all eight native
facings and protected paired mattes. Numeric checks are not visual acceptance.

Measured neutral medians (stock pooled reference128):

| Region | Before | Corrected canonical | Corrected eight-facing aggregate |
|---|---:|---:|---:|
| Hoplite shield | 202.0 | 134.0 | 134.0 |
| Sentinel shield | 92.9 | 128.5 | 141.9 |
| Vanguard kite | 109.9 | 135.9 | 140.0 |
| Vanguard triangular | 167.7 | 132.0 | 148.8 |
| Icon Bearer cloth | 105.9 | 128.7 | 133.0 |
| Icon Bearer banner | 126.3 | 137.6 | 131.7 |

All six regions pass the requested correction direction and numeric guide.
Forty native gold/white pairs pass protected matte checks. Thirty-nine raw
alpha pairs are exact; Icon Bearer facing5 has one thin edge pixel with delta11,
accepted by the existing strict pair helper, whose output restores normal
alpha exactly. Ten close/native pairs produce eighty color views with exact
normal mattes and preserved fixed unmasked artwork. Sol inspected all sheets
and the native-facing contact sheet; author source acceptance remains pending.

The region masks are diagnostic: G identifies shield/banner, B identifies
cloth, while R remains the team signal. Their channels must not be installed
as the native cutaway mask. Production finishing creates the actual game G
channel. Hoplite already supplies raw shield G through its atlas provider.

Vanguard/Icon Bearer raw auxiliary passes differ in Red from the actual tint
mask; selecting the active output emitter did not resolve that discrepancy.
Its render/denoising cause remains unconfirmed. `bind_regions.py` preserves
raw `regions.png`, takes its G/B labels only, and writes `regions_bound.png`
with authoritative `mask.png` Red/alpha byte for byte. `region_binding.json`
records input/output hashes and raw differences. Preview tint always uses
the actual mask. These diagnostics never become installed cutaway masks.

Use the bundled Python for `extract_reference.py`, then `reference.py`.
Headless Blender 4.4 runs `render.py -- Sentinel`, `render.py -- IconBearer`,
`render.py -- Vanguard`, `render.py -- VanguardClose`, and the four
`render_hoplite.py -- <gold|white> <native|close>` routes. `R3_REVIEW_OUT` selects
an isolated trial directory for the first renderer. One process at a time,
two CPU threads, Cycles OptiX; no game launch or desktop input.
Use `VanguardMasks`/`IconBearerMasks` only to add source diagnostic masks to an
existing matching trial, then run `bind_regions.py`, `compose.py` and `check.py` with bundled
Python. `compose.py`/`check.py` explicitly select the preserved trial inputs.

Current outputs are source frames rather than finished atlas pages: no final
shadow/outline, installation or whole-animation acceptance is claimed. Carry
the approved calibration through every current main/private/overlay bank
after the author's color verdict, preserving other unit owners' latest work.
