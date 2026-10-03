# Cataphract shield comparison — R26

Mounted review of **21 shield options**: seven triangular kites, seven almond
kites, and the seven approved Sentinel small round shield styles. This is an
offline static art preview; no sprites, game data, installation or unit stats change.

The immutable R25 Cataphract source and exact SHA are in `manifest.json`.
Every kite uses its approved isolated library from `art/cataphract/shields/catalog.json`
on that same rider and horse. The round shields use the exact packed Sentinel
sources in `art/cataphract/shields/sentinel_round_sources.json`, read-only.

Round mounting preserves the 0.55 m Sentinel diameter. The source's rear grip
anchor maps to the existing Cataphract forearm-pad anchor `(0.4332, -0.0063, 0.2927)`
in carrier space, and the original outward face aligns with the native shield
face. Board, rim, grip, UVs and source materials are reused unchanged. No rider
joint, hand, horse or body modifications. Orbit cameras; never rotate the actor,
whose inherited surface-deformation setup depends on its saved pose.

Round `SHCDE_Team_Color` RGB is changed only in render memory, using the source
shader's 0.67 convention and the Cataphract red palette. Fixed icons remain under
the original source shader. The FACE `sprite_team` attribute and material's
`team_mask_output` identify team-eligible pixels; the kite mask adapter must not
be applied blindly to these shields or it will recolor fixed artwork.

## Reproduce from repository root

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_sentinel_round_r26/build.py -Tag cat_round_r26_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_sentinel_round_r26/render.py -Tag cat_round_r26_render
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_sentinel_round_r26/render_kites.py -Tag cat_round_r26_kites
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_sentinel_round_r26/verify.py -Tag cat_round_r26_verify
python art/cataphract/candidates/shield_sentinel_round_r26/compose.py
python art/cataphract/candidates/shield_sentinel_round_r26/finalize.py
```

Headless Blender 4.4, two CPU threads, BelowNormal; production `hoplite-b`
lighting, 16 samples, Standard color management. Composition only places and
resizes recorded renders; it does not paint any shield or unit pixels.

`saved_checks.json` records static fit, original Cataphract mesh/rig/material
preservation and donor mesh/material hashes. `donor_attribute_checks.json`
also verifies source face eligibility, UV names, corner normals and mask-output
properties. Both media receipts bind each image to the exact inputs and image SHA.

**Review status:** the kite artwork and Sentinel patterns were already accepted.
The new round shield's mounted fit awaits author review. Static preservation is
not a complete-action collision pass. Before sprite export: review full actions,
implement and validate the native pixel mask, extend the appearance selection
axis without changing the existing horse/weapon/gold cycles, and confirm deployment.
Existing source license restrictions remain; no new release clearance is claimed.
