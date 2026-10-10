# Floating back shield: Sentinel R48 receiver

Issue: U-SEN-03. Author report, 2026-10-09:
“No need to show the bow, his shield is floating.”

Failed baseline: `art/hoplite/actions/dig_equipped_shared_r48/out/sentinel_dig_trial3.blend`,
SHA256 `77c5f3f4d9fe7e6b59e29786472fc0e82c1fe9a1dacb490bbe961c2e31614bde`.
This was a 3D receiver preview, not a new installed dig bank. The installed
stationary dig/fill placeholders remain unchanged.

| Requirement | Check / state |
|---|---|
| Hide bow while digging | Bow/string hidden; original arrow visibility retained |
| Seat round shield against actual back | Baseline RED / R79 GREEN actual armor-to-handle gap; native pixel review |
| Preserve approved digging | 65 bones, shovel and 14 grains at 769 saved/reopened times, zero change |
| Preserve model/look/other kit | All mesh, UV, weight and material-slot hashes equal; protected actions equal |
| Avoid moving shield into body/quiver | 97 actual equipped-surface samples, zero detected crossings |
| Complete current-loop appearance | Native side/rear/game loop; author verdict pending |
| Game delivery | Out of this correction's scope; no install/game launch |

Observed defect: the original preview shows an excessive back gap. Reproduced
geometry defect: the inner handle is too low and 18.46 cm from the cuirass at
the largest measured phase. The prior receiver's sparse collision pass and
increased stand-off controlled clipping but did not test back seating. A
contact-free shield is not necessarily correctly attached. Confidence: high.

The initial R79 translation search kept the handle below the torso and found
no feasible mount. It failed before saving. Preserve its recipe/log in
`out/straight_translation_red.py` and `out/straight_translation_red.log`.
The corrected search includes the actual upper-back height, then selects a
close rigid mount without modifying the body, shield size or quiver. Its
search diagnostics are `out/fit_search.json`; source bounds are
`out/source_geometry.json`.

`contact_regression.py` uses the same evaluated armor and inner-handle nearest
surface measurement on both scenes: baseline fails the declared 1 cm seating
tolerance; candidate passes. This is geometry evidence, not an emulator or
in-game proof. `verify_saved.py` independently reopens source/candidate to check
the complete protected movement and assets after saving.

Process safeguard implemented in this case: require actual back-contact
distance as well as equipped intersections, complete-loop side/rear pixels,
and saved/reopened preservation. Do not treat a BVH pass as visual acceptance.

Audit: Sol self-review, 2026-10-09; not an independent reviewer. Scope is only
dig equipment. No rig, pose, fingers, palette, shield shape, runtime, other
actions or game files changed. The original native source is the rollback
checkpoint. Remaining: author appearance verdict, reverse fill, full shield
variant/facing sprite banks and later guarded deployment. U-SEN-03 stays open.
