# R35 source-input fit review

Read-only diagnostics for the approved R34 Lord source:

`C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend`

SHA256 `5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4`.

Exactly one headless two-thread source inspection produced the frozen native frame240 surface capture. It saved no Blender model and started no cloth solve or render. The inspection then stopped on NumPy integer JSON serialization; the completed NPZ was retained and independently checked against the root source input. All later work in this folder is ordinary Python/NumPy over that immutable capture.

## Actual source evidence

Capture:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/input_fit_review/diagnostic_v1/source_surfaces.npz`

SHA256 `1df97af0279ece43543fec48406796fd943f56a555f00c22910ff97bfbf6ff04`.

The exact source sheet is1073 vertices,29 by37, and37 pinned neckline vertices. Initial free-sheet contacts reproduce the native BVH source counts exactly: left proximal9, left lower39, left shoulder84, right shoulder8, left upper33, and left elbow25. None of these original armor contacts touches a pin. The radial direction points forward into the left armor on several contacting vertices, so it was not a justified escape direction.

The parent's native V3 radial probe failed at105mm with left shoulder38/upper46 remaining. Native V4 pure+Y failed at105mm with shoulder36/lower16 remaining. Native V5 rearward/outward failed at105mm with shoulder52/upper23 remaining. These are rejected source-input fits, stopped before a model save/cloth solve. Their parent logs remain authoritative for native results.

`analyze_rearward_v2.py` completed the unchanged105mm pure+Y probe. Its remaining shoulder36/lower16 contacts before smoothing independently reproduce the parent's native V4 counts. `analyze_arrays.py` records the separate diagonal array probe; that direction also failed and is not an accepted fit. The first slow all-triangle repeated analysis was stopped only at its owned Python process; its script/logs are retained. No native source geometry changed.

## Measured finite posterior envelope

`posterior_requirement.py` records actual intersecting source-triangle X/Z footprints, conservative selected actual body triangle rearY, and required posterior input offsets at14mm clearance. Receipt:

`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/input_fit_review/posterior_requirement_v1/receipt.json`

The maximum initial requirement at the left shoulder is151.286mm, at cloth triangle426, source vertices218/219/255, rows5/6, columns33/34. The left upper requirement reaches121.012mm. This proves the105mm probe limit was insufficient without guessing a larger bound.

All-body max rearY is556.824mm, from boot armor. The resulting661.208mm global allowance is a sanity bound only. An actual shoulder target must use its own fixed X/Z footprint; whole-height boot bounds would inflate the garment incorrectly.

## V6 semantic and actual-input review

The parent's frozen `fit_input_v6.py` correctly uses selected actual armor triangle extents, monotone posterior depths, unchanged X/Z and exact pins, and repeat querying for newly touched surfaces. Six scalar continuity passes operate only on the source input, never on raw simulated cloth.

Its final `free()` gate deliberately excludes every pin-adjacent triangle, including newly created contacts with previously clear body surfaces. Therefore its reported zero free-sheet intersections does **not** establish that the neckline attachment strip stayed clear. This distinction must remain explicit during native and visual review.

`review_v6_contacts.py` independently measures the actual root-written V6 input, with exact source X/Z and all37 pins confirmed. Receipt:

`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/input_fit_review/v6_contacts_v1/receipt.json`

Actual maximum input displacement is288.701mm. Newly created intersections are localized entirely to row0→1:

- Torso94, columns27..36; all94 pairs new.
- Original body24, columns30..36; all24 pairs new.
- Throat1, columns35..36; new.
- Excluded neck guard244, columns26..36; all244 pairs new.
- Excluded helmet152, columns29..35;146 pairs new.
- Clasp10 remains at the other end, columns0..1; one pair new.

No remote free-sheet intersection occurs among those six checked surfaces. The cause is the new row1 posterior displacement with the row0 front neckline held fixed, creating a strip through the torso/neck region. These are newly generated attachment-strip contacts, not retained source contacts. Parent owns native cloth evaluation and any subsequent garment-fit change; no simulation, visual correctness or safe publication is inferred from these arrays.

The crossing predicate is two-sided inclusive segment/triangle intersection. It is not a coplanar or closed-volume clearance certificate. Source geometry, pins, and prior failed recipes remain preserved; no runtime/game/desktop operations or Git mutations were performed by this review.
