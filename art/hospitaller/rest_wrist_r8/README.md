# Sword-Down Rest: Wrist R8

Scope: PROPOSED separate static sword/shield rest, not an approved action or game
installation. The author rejects R7's rolled-over fist and backward-pointing
blade. Preserve its source and evidence, including the passing but insufficient
R7 anatomy report. X-ORDERS-03 remains OPEN.

The actual source is R7 `sealed_g/rest_guarded_r7.blend`, commit `f2ddc3e6d0`,
SHA256 `8b9c6429aee686b77e919936a77d393d3f47dfd86fa24aa8d63df8ffdd7474fd`.
The scratch session is `hospitaller-rest-wrist-r8-20261009` under Local Temp;
selected candidate is `candidate_f/rest_wrist_r8.blend`. Exact hashes, original
curve/asset checks, contact results and review identities are in `manifest.json`.

## Operation

`build.py` keeps the original physical fist, fingers and all four sword mounts.
The endpoint-first audition fails under the added rest-style wrist bounds;
`solve.py` instead derives a complete native arm from down-forward blade
orientation, modest native wrist swing and calibrated elbow flex/pronation.
It does not rotate the sword separately inside the hand. Only right Arm,
ForeArm and Hand pose channels change. All other body channels, source actions,
equipment scale, left shield, rest skeleton, mesh/weights/UVs, materials, images
and the existing frozen garments remain protected.

`guard.py` reuses R7's exact active native elbow limits and adds a pre-key
rest-purpose gate: wrist axial roll at most15 degrees, measured axis bend at
most30, sword down-forward. These are local style constraints, not clinical
ROM or proof of a complete motion. No new native wrist constraint is claimed.
Saved-file sampling and real +/-30-degree native wrist mutations test the
stricter gate and exact rollback, separately from the old elbow guard.

## Reproduce

Use Blender5.2 headlessly with `--python-exit-code 1`, four threads and the pinned
R7 source; all output directories must be fresh. `build.py --source SOURCE --out
OUT` produces the separate scene/fit receipt. `audit.py --baseline SOURCE
--candidate CANDIDATE --out OUT` checks protected assets, original curves and
five saved static samples. Reuse `../rest_pose_r6/audit.py` against the pinned
R5 source for actual sword/glove/body, selected forearm/torso, shield/helmet/body,
floor, scale and mount checks. Both saved-file audits must pass. The final audit
may reuse `--baseline-assets` from E's actual protected-asset report only after
verifying the exact R7 source hash. Candidate geometry/materials/images are
always freshly captured; rest, source curves and original hand edges are
freshly read from both scenes. This avoids repeating the unchanged source's
large semantic snapshot, not the final candidate checks.

Render with `../rest_pose_r6/render.py --source CANDIDATE --out OUT`, then repeat
with `--diagnostic` to hide shield/cloak/mantle only for the arm proof. `compose.py`
uses those renders, the preserved R7 diagnostic bank, the native game palette
and Arial to make four PNGs. It refuses overwriting the Downloads copies and
verifies their hashes. `record.py` binds these actual receipts; run
`python -m unittest discover -s art/hospitaller/rest_wrist_r8 -p test_record.py`.

## Review And Limits

Five equipped and three unobstructed fixed Cycles32 angles plus the matched
true-side R7/R8 comparison are self-reviewed. The original fist now follows a
relaxed arm and the blade travels down-forward instead of behind him. The
chest-level shield and sword size are unchanged. Downloads names begin
`Crusader_Rest_Wrist_` and end `_R8B.png`. Earlier E `_R8.png` images remain
preserved as a rejected clothed fit, superseded by F: E's relaxed arm still let
the frozen cape flap hide part of the hilt. F checks all four sword parts against
the actual frozen mantle/cape surfaces and adjusts only the arm carry.

Frozen mantle/cape contact debt is inherited, not solved or rebaked. This is
not a complete idle or attack animation, all-shield fitting, native sprite bank,
runtime integration or installation. Original two-handed and mounted approvals
stay scoped and untouched. New author review is pending.
