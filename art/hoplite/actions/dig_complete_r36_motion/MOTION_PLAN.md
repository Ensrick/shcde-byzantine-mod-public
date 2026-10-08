# R36 complete dig — AO review candidate

AO connects the corrected initial hold to actual soil insertion, lower-hand
lever, loaded lift, side release and empty recovery. It remains
`IN_DEVELOPMENT`, author review pending. No approval, shared-bank publication,
export or installation occurs; B4 remains installed and U-HOP-02 remains open.

The selected native is `out/hoplite_complete_r36_ao.blend`, SHA
`01e0d0f271f417c98c65fc09262e3f48ef2a5cb2ada9b9028d22b99a6a84fd3c`.
Its exact input is `out/recipe_ao.json`, SHA
`acec6d65b7c7725382682d1333dfe5a25750861d32ebe5cccf3083145df63aaf`.
The scene runs 5.9 s at 60 fps, frames 1–355, with 709 authored native keys at
120 Hz. The historical `cycle.json` is not the selected recipe.

| Phase | Time | Implemented motion |
| --- | --- | --- |
| Approach and brace | 0–1.00 s | Airborne tool approach; pelvis prepares arm workspace |
| Ground pressure | 1.00–2.30 s | Blade reaches 8 cm burial; RH extends and drops relative to chest |
| Lower-hand lever | 2.30–2.85 s | 6° handle-down/blade-up rotation about the exact lower hand |
| Loaded lift | 2.85–3.35 s | Tool rises 13 cm; pelvis follows upward 7 cm |
| Side release | 3.35–3.95 s | Coherent 14° body/tool turn; ballistic release at 3.65 s |
| Empty recovery | 3.95–5.90 s | Continuous elbow anchoring and exact empty seed reset |

Preparation shifts the pelvis (+4.823, −14) cm and drops it 14.992 cm.
Across pressure, the pelvis rises to a 5 cm drop and the native spine banks
−15° about the fixed horizontal anatomical front
`(-0.950487733, -0.310762197, 0)`, distributed 50/30/20% through spine_01/02/03.
Banking starts at 0.95 s. Original feet are replanted with native leg rotations
and unchanged rest lengths. Held seed clavicle bases remain protected.
Preparation and pressure body contributions must be reviewed separately.

Independent saved mechanics passes all 709 full/half samples in
`out/independent_ao_mechanical.json`, SHA
`8c181dc232b9927e05b5c531f6f76901cc093ab0cbb6c77d3e44f58944c03135`.
Both full hand/tool contacts, original numerical joint caps, native bind hinges,
assets, fingers, feet, shield mount, soil landing and loop reset pass.
Maximum native rotation speed is 239.856°/s against the same 240.001°/s gate.
Measured contact-to-burial RH elbow descent is 4.352 cm world and 11.706 cm
chest-relative; flexion changes 65.017→53.010°. Blade burial is 8 cm.
These measurements demonstrate stronger arm extension; they do not certify
force, impact, naturalness or equipment clearance.

Both complete corrected-seed hand/tool matrices stay fixed. There is no hand
slide, independent fist orbit, finger edit, rest change or limb stretch.
Rigid shaft roll moves the tool and both grasps together. Protected p14 is
opened for source calibration before the corrected seed is reopened.
The source-only BOTH rest-plane correction fixes the former RH 70.77358° and
LH 16.07128° hinge-axis errors while retaining all numerical physical caps.

The frozen motion overlay checks world AND native-basis rotations at the same
4°/60-Hz target, with a 0.002° selection margin and sealed 1/120 s timestep.
The separate interior overlay selects wrist ellipse ≤0.9999; the original
physical guard remains 1.0. AI's measured native ellipse 1.0000105 was refused,
not accepted by widening a cap. Full AO native application and the independent
saved guard pass. `out/native_both_motion_interior_helper_checks.json` passes
the separate bounded hold/purity/rollback and tiny paired native motions.
Injected inherited-metric fixtures test the 0.9999 selection boundary; they
are unit tests, not another native pose calibration or full-motion certificate.

Soil retains original p14 blade-relative attachment while loaded, then releases
with the actual tool derivative at 3.65 s: approximately
`(+0.413462, +0.141485, +0.099975) m/s`. Gravity is 9.81 m/s². All XYZ stop at
the first actual lowest-vertex ground impact (3.861093 s), then soil hides at
5.8 s before the exact empty reset. The side cast is modest and may read as a
short low drop. Head tracking stays within a 14° local adjustment and resets.

Independent equipment geometry samples all 355 full frames and is REFUSED in
`out/independent_ao_geometry.json`; all 709 mechanics still pass. LEFT new
forearm enclosure occurs at 196 frames (maximum 30 vertices), despite zero new
centreline samples. LEFT coat crossings reach 367 pairs; RIGHT shield crossings
occur at 97 frames and reach 191 pairs. RIGHT arm-plus-padding/coat crossings
also reach 21 pairs during lever/lift and remain reported, not geometry-cleared.
The selected AO material identities are not independently classified.
Independent pixels are reviewed in `out/pages_ao/motion_pixel_review.md`, SHA
`e60b2fa11ac1f850332112e5c1be799ac0281ad6e1e918a6abeb41f8c06d944c`:
32 native-resolution pages cover all 380 rendered PNGs (95 timestamps in each
of four directions), plus 14 raw rechecks. The RH arch is lower than AF, but
the elbow remains near the shoulder with body movement; a conspicuous isolated
down/front thrust is not established. The pry is shallow and the release reads
as a short near-boot dump. LEFT sleeve patch/occlusion and RIGHT shield overlap
remain visible. Grips/cuffs have no obvious sampled inversion or disconnection,
and the sampled empty endpoints match. Unsampled frames and hidden joins are
not visually certified; the actual geometry refusals remain open.
The four-view draft is under
`art/hoplite/review/dig_complete_r36_motion/review_ao/publication_manifest.json`.
The seed's nine legacy-selected donor-arm clothing/coat identities and 148
combined contacts remain OPEN. Earlier Z/AF motion also produced new skin/cloth
enclosure and arm/shield crossings despite clear 33-point forearm proxies.
Those earlier contacts include skin-textured faces and are not waived as
clothing. No mechanical pass establishes that padded sleeves clear equipment.

Z's full keys passed but half-frame contacts failed. AA's 120 Hz bake fixed
contacts but native recovery speed failed; AF's separate native-motion overlay
passed mechanics and remains a weak-pressure, geometry-refused fallback.
AB–AI bounded stronger routes retain their first refusals. AJ–AM cleared
pressure but the 12° lever was unreachable; AO uses the measured feasible 6°
lever, gradual −4° rigid lever roll and a further 2 cm lever pelvis descent.
Failed recipes and receipts remain unchanged evidence.

`out/diagnostic_valid_f139.blend` is a KEYED_PREFIX_DIAGNOSTIC with live actions,
despite its historical static marker. Transaction and prefix receipts confirm
preserved actions, key coordinates, pose and full timeline. Render frame 139
from the complete AO action; do not treat the prefix as an unanimated scene.

`out/source_body_action_ao.json.gz` stages 709 matrix-basis samples for the 65
native rig bones with source hierarchy/rest and mechanical pins. Its status is
`CANDIDATE_UNAPPROVED`; equipped geometry is false, no shared bank was changed,
and humanoid retargeting is not certified.

KayKit's native Dig/Digging supplies rhythm and lever reference. Its donor has
no shovel mesh, so inferred prop motion does not prove two fixed grasps.
