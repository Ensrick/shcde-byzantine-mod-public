# R93 - shoulder/collar clearance trials on the approved R92 cape: all rejected

Goal: reduce the armour crossings left in the approved R92 cape (author,
2026-10-05: "Great! I like it.") without changing its look. Outcome: **three
collider changes all made it worse; R92 stays the current cape.** Nothing here is
exported, installed or sent for approval. These are diagnostics, kept so the
same trials are not repeated.

## Diagnosis (R92)

- `diagnose_collar_r93.py` -> `diagnosis.json`: the loop's 981 crossing pairs
  (32 of 121 frames, draw phases) are the cape's **front edges** (columns 46-48
  and 5-8, rows 2-9) against **Warrior_Strips** (821) and Warrior_Shoulder (114).
  The collar itself: 8.
- `diagnose_hulls_r93.py` -> `hull_diagnosis.json` (raw final cycle, 3,225
  pairs): 1,662 hit armour outside every collision hull (the bow-arm strips
  swing forward, out of the rest-cut shoulder hull); 1,471 have the cloth inside
  `BR_R89_Closed_left_shoulder`; 92 other.
- `probe_armour_groups_r93.py` -> `armour_groups.json`: the armour has no usable
  bone weights, so hulls cannot be split by bone.
- Rigid-fit residuals of R92's hulls over the shot: torso 0.244 m, left shoulder
  0.176 m, right shoulder 0.300 m, hood neck 0.096 m, head 0.043 m. The
  rest-cut hulls distort heavily as the arms move.

## Trials (`mantle_collar_r93.py`, reusing R92's capture by hash)

Vertices that move more than 3 cm relative to the chest and sit outside the
neck column (|x| > 0.12 m) were treated as arm armour.

| Trial | Change | Input fit | Raw armour / arms | Raw seam |
|---|---|---|---|---|
| R92 (approved) | - | 55.3 mm | 131 / 0 | 127 mm |
| 1 | arm armour gets hulls by nearest arm-skin segment | 99.5 mm, guard (< 90 mm) stopped it | - | - |
| 2 `split` | arm armour removed from hulls + exact arm armour collider | 43.9 mm | **3,425** / 0 | 371 mm |
| 3 `add` | R92 hulls unchanged + exact arm armour collider | 55.3 mm (= R92) | **479 / 254** | 248 mm |

Trial 1's arm hulls were not rigid (residual 0.37-0.44 m). Trial 2's smaller
hulls opened holes the thin strip surface could not close. Trial 3's thin strip
surface snagged the cloth and pushed it into the arms. Receipts: `try2_*`,
`try3_*`; bake summaries `try*_refit_summary.log`.

## Lessons

- Do not add the thin exact strip surface as a cloth collider; it snags.
- Removing armour vertices from the convex hulls opens holes; the R92 hulls,
  though distorting, are the best collider set found.
- The `refit_saved_mantle_r89.py` hooks (`ARMOUR_SELECTIONS`, `EXTRA_COLLIDERS`)
  default to None, so R89/R92 behaviour is unchanged.

R92's remaining clipping (loop peak 66 pairs, front edges at the shoulders
during the draw) was visible in the video the author approved. Next is the
standing cape, built the same way as R92.
