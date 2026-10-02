# Sentinel Hoplite-pattern review R11

Request: adapt the same Hoplite shield patterns to the accepted round Sentinel
shield. Show all designs so the author can decide exceptions after seeing them.
No patterns excluded or selected yet. R10 boss removal accepted by "Good".
Baseline ../no_boss_r10/Sentinel_No_Boss_R10.blend SHA256
78a6e4b95642d48ae519bd94e1667a0b503f2214ea8491e45a622698ab0d4044.
Source inventory: art/hoplite/shield_icon_candidate/patterns.json, six non-plain
patterns, using revised shield-wide crosses and lighter-star sources.
Allowed: round-layout artwork, one additional planar pattern UV layer, and copies
of the accepted outward team-paint shader. Protect original board UVs/geometry,
rim, grip, mount, no-boss center, body pose/fingers/rig/actions and other materials.
Preserve original Chi-Rho pixels and sign proportions; use source SVG/code-native
motifs/colors for other patterns. Refit border rings to circle; place cross symbols
equidistant between their axes and circular boundary. Fixed art stays outside team
tint, field and shaded star band follow team. Labeled selection first; red/blue
close grids, whole-figure and side/three-quarter proof; static material review only.
Author exclusions/approvals pending, no sprites, runtime or randomizer integration.

Review numbers: 1 Chi-Rho, 2 flower/border, 3 crescent/star, 4 tetragrammatic
cross, 5 cross/four discs, 6 lighter eight-point star. The plain accepted R10
baseline remains available. `manifest.json` freezes candidate, artwork, adapter
and preview hashes; each variant has its own audit. Original standing issues
remain recorded in CURRENT_REVIEW; these shader variants do not certify motion.

Reproduce locally: run `prepare.py` with Python/Pillow/NumPy. Copy the exact
original `C:/Users/danjo/Downloads/Red_Chi_Rho_sign.png` into ignored `_source/`
(SHA recorded in manifest is asserted by build). Chi layout is in `chi_layout.json`, equal-axis
projection only. For each key, `./run.ps1 build.py -Extra <key>`, then
`./run.ps1 review.py -Extra @(<key>,'red')` and likewise blue. Run
`./run.ps1 audit.py`; finish with Python `compose.py` then `catalog.py`.
Candidates are clean saved scenes; review.py applies the local R6 dressing
adapter in memory, never saving borrowed preview kit. Blend files remain local
ignored build artifacts, while packed source artwork is retained in each scene.

Implemented local lesson: a shield's raw imported front/up axes determine the
pattern projection, independently of its mounted world orientation. Prove the
selected face with a diagnostic, preserve original UVs for rear wood/rim, and
add an explicit named UV for the continuous board/cap paint. Reuse fixed motifs
with equal-axis scaling; rebuild borders and quadrant placement for the new
boundary instead of stretching an oval decal into a circle. Render each saved
candidate in a fresh process: borrowed bow dressing caches mesh references that
become invalid if another .blend is reopened in the same dressing process.
The audit reads clean scenes without invoking that cache. A face team flag alone
does not distinguish fixed emblems: the pattern shader also provides alpha-based
pixel eligibility. The sprite exporter has not been connected to that node yet.

Subsequent author verdict, 2026-10-02: "I like them all" accepts all six R11
patterns. approval.json records the accepted hashes; frozen render manifests
retain their original pre-verdict state. CURRENT_REVIEW/R12 track later sizes,
border rings and the additional diamond variant.
