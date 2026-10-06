# R94 - Border Rider standing cape, forward stationary shot

The approved R92 cape (author, 2026-10-05: "Great! I like it.") carried onto the
standing forward shot, with the round Chi-Rho shield. Same garment, solver
settings, colliders and approved motion; the horse stands (R88 stationary
lower body). **3D-APPROVED, author 2026-10-06: "The video looks good."**
Not exported or installed.

## Review

- [Four-second loop, repeated three times](stationary_loop_cloth.mp4),
  [GIF](stationary_loop_cloth.gif), [phase stills](stationary_loop_cloth_phases.jpg).

## How it was built

`mantle_round_r92.py` with a shot and folder argument (the R89 scripts now take
`recipe.SHOT`; riding stays the default), output here (`_work` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r94_work`):

    capture,stationary_shot,standing_cape_r94
    refit,stationary_shot,standing_cape_r94
    loop,stationary_shot,standing_cape_r94,1
    py -3 compose_round_r92.py stationary_loop standing_cape_r94

1. Capture: 120 samples plus endpoint, all motion guards pass.
2. Bake: garment input fit identical to R92 (137 vertices, 55.3 mm), 811 native
   samples. Raw: seam 88.1 mm, armour peak 198, arms/horse/quiver/spear/shield 0.
3. Loop: the default (last two cycles) touched the shield (4 pairs) and the
   loop guard stopped it. `probe_loop_cycle_r94.py` (`loop_cycle_probe.json`)
   tested every adjacent pair: cycles 3 and 5 touch the shield; **cycle 1** is
   clean with the lowest armour peak, so `loop_mantle_r89.py` gained
   `LOOP_CYCLE` (default None = last pair) and this loop blends cycles 1 and 0.

| | R92 riding (approved) | R94 standing |
|---|---|---|
| Loop deviation from raw | 136.8 mm | 94.3 mm |
| Loop peak armour crossings | 66 | 75 |
| Loop arms / horse / spear / quiver / shield | 0 | 0 |

Fresh-file audits pass: `stationary_shot_saved_audit.json` (811 keys exact,
13 enabled colliders, 22 protected displays keep materials and UVs) and
`stationary_loop_saved_audit.json` (121 loop keys exact, raw display intact).

Covers the forward stationary shot only; other aims, rest, attacks, deaths and
transitions are not done. Remaining clipping is the same kind as R92's (cape
front edges at the shoulders during the draw).
