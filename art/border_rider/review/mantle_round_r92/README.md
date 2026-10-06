# R92 - Border Rider mantle on the round shield, forward riding shot

The author rejected the teardrop on 2026-10-05 ("I changed my mind on that
shield, keep him with a round shield. This one clips too much."). R89's cape was
baked with the R90 teardrop, so this re-runs it with the original round Chi-Rho
shield. It is also the first run of Sol's refactored clean path
(capture -> loader -> loop), which R89 left unexercised.

**3D-APPROVED look, author 2026-10-05: "Great! I like it."** (forward riding
shot only; clearance work below still open). Not exported or installed. R80-R87 riding
and R88 stationary approvals are unchanged.

## Review

- [Four-second loop, repeated three times](riding_loop_cloth.mp4),
  [GIF](riding_loop_cloth.gif), [phase stills](riding_loop_cloth_phases.jpg).

## How it was built

`candidates/shared_mount/mantle_round_r92.py` runs Sol's R89 scripts with their
output redirected here (`_work` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r92_work`), so R89's scenes and
hash-linked receipts are untouched. Script changes: `refit_saved_mantle_r89.py`
gains a `round` mode (the full six-cycle bake without the teardrop; `full` is
unchanged), and `loop_mantle_r89.py` falls back to the round shield as its
contact target when no teardrop exists. Commands are in the wrapper docstring;
media from `compose_round_r92.py`.

1. **capture** from the uniform-scale Spearman candidate: 120 native samples plus
   endpoint, all motion guards pass (`riding_shot_capture_receipt.json`).
2. **refit** loads that capture by hash (not Sol's rejected-hull fallback).
   The garment input fit is **identical to R89** (137 corrected vertices,
   55.283 mm maximum, 43.907 mm neckline), so the clean capture reproduces the
   same rider. Same solver settings as R89, 811 native samples.
3. **loop**: the same smoothstep blend of adjacent same-phase cycles as R89.

## Numbers against R89

| | R89 (teardrop) | R92 (round) |
|---|---|---|
| Raw cycle seam | 61.962 mm | 127.376 mm |
| Raw peak armour crossings | 133 | 131 |
| Raw shield contact | 0 | 2 triangle pairs, frames 796-797 only |
| Loop deviation from raw | 103.238 mm | 136.757 mm |
| Loop peak armour crossings | 148 | **66** |
| Loop arms / horse / spear / quiver / shield | 0 | 0 |

Raw cycle-to-cycle seams vary from 75 to 159 mm across the six cycles: the
cloth never settles into an exact repeat, which is why the display loop is a
blend. The loop is not pure raw physics.

Fresh-file audits (`verify_mantle_r89b.py ... mantle_round_r92`) pass:
`riding_shot_saved_audit.json` (811 keys exact, 13 enabled colliders, 22
protected displays keep their original materials and UVs) and
`riding_loop_saved_audit.json` (121 loop keys exact, raw display intact).

Still open: collar/shoulder clearance, the armour crossings, standing cape and
every other action, then export. Nothing here is visually approved.
