# Hoplite gold R52 — 2026-10-11

Author rejects cream/beige shield symbols and requests gold comparable to Sentinel.
Latest clarification: “The crosses need gold, and the compass needs that part
around the edges to be gold”. Flower and crescent/star stay white. Review requested
on yellow, blue and red teams. U-HOP-04 remains open; no installation or acceptance.

## Reproduced cause and correction

R50's four gold sources contain the R6 `#fff0bd` cream constant. R51 verified
all545 installed bytes against R50, so replacement with an older package was not
reproduced. The color recipe itself differs from the requested Sentinel reference.
Sentinel R63 records `#f1be6a`, taken from the original Chi-Rho motif; the existing
R65 Sentinel reference renders are reused unchanged and verified against their
recorded hashes. This is a source-art palette finding, not a live shader audit.

Four isolated Hoplite candidates use that exact sRGB gold, converted to linear
for the shader. Only `Hoplite_Pale_Cream_Gold` output color changes. Scope:
Chi-Rho; cross/Bs; cross/discs; compass edge ornament selected by the existing
gold-only mask. Blue compass facets, both white designs, alpha/motif layout,
team-color field, shield geometry/UVs/weights/mount, stored pose, packed images
and other materials stay protected. Each painted board has576 selected faces.
Candidate scene paths and hashes: `candidate_manifest.json`.

Four saved/reopened candidates pass the protected scene snapshot and exact
material-link/other-socket checks. Three team-color comparisons and matched
before/after frames show the cream-to-gold change. Eight new close/native camera
runs produced12 beauty/mask pairs: four close-ups and two native facings per
design, all at phase22, Cycles24samples. Native previews are pre-export sources.
Coverage does not include whole animations, every facing or live game rendering.

Same-agent inspection opened all three Sentinel/Hoplite sheets, the matched
before/after sheet and the final native proof. Warmer gold is visible on all three
teams; yellow has less contrast than Sentinel's darker field. The team field is
unchanged because this correction targets symbol color. Author verdict pending.

Review output: `C:/CodexArtReviews/hoplite_shield_gold_r52`:

- `sentinel_hoplite_yellow.png`, `sentinel_hoplite_blue.png`,
  `sentinel_hoplite_red.png`: Sentinel reference above revised Hoplite, six common
  patterns, source Cycles previews rather than game screenshots.
- `hoplite_before_after_gold.png`: matched previous cream versus gold.
- `native_gold_teams.png`: native1×/4×, two facings, all three teams.

Two local runner errors are preserved outside Git: `build_attempt1.log` records
a stale Blender material handle after reopening (fixed by capturing its name);
`render_attempt1.log` records the renderer's repository-relative config requirement
(fixed by using the unchanged frozen source config). Neither wrote into the game.
Sentinel/Vanguard and existing R50 installation are unchanged. Source approval,
sprite export, complete-bank checks, install and author live acceptance remain.
