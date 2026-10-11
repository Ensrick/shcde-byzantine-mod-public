# Independent front15 plan scope review

**PASS for the serialized weight plan; no native or visual acceptance claimed.**
Read-only review of `gradient_v2_front15/preview.json`, 2026-10-11. No Blender,
model save, field-module edit, Git, shared-document edit, game or desktop use.

The exact native source is R30 SHA
`160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08`.
The preview SHA is
`eebb482fb41fd9ad75481dd92d52ef38972b8d6397d29f3c15a6314dcecda635`;
its profile SHA equals the current `gradient_profile.py` SHA
`2fd30cfca9609735d2a511443423f2508b530353a29aa1b16e57f2fe70d2f4f4`.
Frozen `source_belt_field.py` remains
`70ac593637b02a4d1b2d51ac928236e0c861eeee1f30b88b500608248316b984`.

| Planned surface | Changed | Held | Clamped changed queries |
|---|---:|---:|---:|
| Belt | 428 | 0 | 178 |
| Padding | 463 | 0 | 423 |
| Torso | 555 | 919 | 446 |
| Skirt | 1,622 | 560 | 1,242 |

All 3,068 changed rows were independently reconstructed from the exact pristine
source triangle IDs and barycentrics, interpolating the **full named owner
weights first**, then normalizing pelvis/spine_01/spine_02 and applying the
declared mix. Maximum weight error was `2.22e-16`; source full-weight
interpolation error was `1.11e-16`. Receipt amounts, changed-ID sets, held-ID
complements and query-receipt ID sets match exactly. All planned rows remain
normalized within `1e-6`.

The skirt's raw coordinates, faces, UVs, group order and material slots in the
native capture equal the original seed exactly. All 1,192 source R30 skirt
vertices at raw Z <= .80 have exact original-seed weight dictionaries. Its
existing upper lumbar attachment reproduces the original single blend within
`2.97e-8` Float32 error.

For front15 the independently verified amount is
`a = t + (1-t)*.15*f`, where `t=smoothstep(.80,.87,Z)` and
`f=1-smoothstep(.4706,.546814,original_plate_U)`.
Every changed skirt row is `(1-a)*original_seed + a*pristine_central_field`.
Exactly 632 lower vertices meet the declared source-UV front exception: 546 full
front vertices retain 85% of original thigh influence; 86 UV-fade vertices retain
85% through 99.9854559%. All 560 lower rear/lateral vertices retain exact original
weight dictionaries. The maximum residual-thigh formula error was `1.11e-16`.

All 146 skirt vertices with .80 < Z < .87 use the original seed once. Blending
the current R30 attachment again would differ from this plan by as much as
`.214568146` in an owner weight; the actual plan matches the original-seed
formula. The 990 upper vertices plus the 632 declared lower exceptions account
for all 1,622 changed skirt IDs.

All 919 torso vertices at Z >= 1.12 are absent from the update dictionary and
therefore hold their exact R30 dictionaries. The torso fade below that boundary
intentionally mixes from the **R30** source dictionary; it is not a claim to
restore the pre-R30 torso. The plan contains weight changes only, and the
executed profile declares raw-surface equality assertions. An independent
unsaved after-state snapshot was not provided, so this review certifies the
serialized plan's scope and recipe, not actual saved raw/modifier/rig state.

Authorities checked: native capture JSON SHA
`efd1cfcccf212a1e2f259c4d3f1021a0b4aff3018e801ec349486c0527c21e77`;
original seed file SHA
`039db0f8336777be59ef754c0aa1cd623ed39820c4a52f271671bef6debab813`
and state SHA
`de001f2615a7a27abc1804235179bd59b51dcea32b5020a0a874b59f8efba9f7`;
mapping_v3 SHA
`ba6d4e89a9692e43bfbf427f341c1882fb8873e55056a48b1931d2b7e7ffaba6`;
pristine belt JSON SHA
`b8a1765056917fe079789bbe6bc379f3a8d2a2bc6ea1d312805bfcdfeab464b0`.

Source clamps are explicit extrapolation, especially across low padding/skirt
regions. Numerical conformity does not establish natural bending, garment/body
coverage, complete native motion fit or the author's acceptance.
