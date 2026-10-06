# Jerusalem R2: solid outer cloth and deep team dye

**State: PROPOSED.** Material-only revision of mounted_lance_r1, baseline
`d9b770ff4610dc20dae66dbfc2b95a3aec29ddaf`. Author review of this candidate is
pending. No animation, atlas, runtime setting or installed asset was changed.

## Scope

The tabard keeps its existing quarter boundaries and counterchanged five-cross
Jerusalem chest emblem. The mantle and cloak become solid deep team colour; the
existing left-shoulder Jerusalem emblem becomes white. Its UV placement and size
are unchanged. No new back emblem was added.

The mounted Jerusalem candidate gets the same rider cloth. Its shield, front/rear
barding and pennon retain quartering, with deeper team-coloured quarters and
prints. Horse, tack, chainmail, shield back, lance and all fittings are unchanged.

## Dye recipe

Reuse `team_colour_r4/material.py::neutral_pixels`, the Hospitaller dye recipe
approved against `1f32c3b07536adb8411968354b5f4021449a12e1` for the starting ready
appearance. Its approval is not approval of this R2 or all actions.

- Take wear/weave variation from the packed purchased `Templar_Base_color.png`.
- Neutral cloth median is 0.26 encoded RGB; black uses 0.13.
- Multiply only masked cloth RGB by the game's unchanged native RGB before
  decoding the new sRGB texture. Blue is palette slot 2, red 1, black 6.
- Use the same dyed texture and original cloth UVs for tabard, mantle and cloak.
- Keep the original white material on the tabard's white quarters. White prints
  retain their existing brightness; team-coloured prints use the deep dye base.
- Mounted quartered kit uses the same native RGB times the neutral dye base.
  Its existing white colour, roughness and normal graph are retained.

The R4 comparison sheet applied native tint to rendered pixels; this revision
puts tint into the actual materials so the colour also participates in lighting
and reflections. The dye recipe is shared, not a claim of byte-identical beauty
renders. Non-cloth texels in the new texture are unchanged, but reflected colour
on neighbouring surfaces can change naturally.

## Reproduce

Run Blender headlessly with `render.py` and these five arguments after `--`:

1. Private Templar R1 `ready/material-candidate.blend`.
2. Private R1 `jerusalem-foot-d` directory.
3. Private R1 `trial-g/jerusalem_blue_mounted.blend`.
4. `../ranger-sprite-prototype/output/team-color-audit/native-palette.json`.
5. A fresh output directory.

The frozen SHA-256 values are checked against the R1 manifest before rendering
and rechecked after saving. Append the original white materials rather than
editing the already layered R1 quartering graph. Sources and previous candidates
are never overwritten. Every new scene packs its new dye image and materials.

Run `compose.py OUTPUT DOWNLOADS_DIRECTORY` with Python, Pillow and NumPy. It
assembles unchanged render pixels and checks twelve matched alpha buffers.
The 4x native proof uses nearest-neighbour; its 1x pixels are not resampled.

## Review and checks

Blender 5.2.0 LTS, Cycles CUDA, 96 samples, Standard/None, inherited source lights
and exposure. Fixed orthographic cameras use 30-degree elevation. Before/after
pairs share the exact same saved scene, frame, camera and render setup.

- Four candidates: foot blue/red/black and mounted blue.
- All mesh vertex coordinates and loop indices unchanged by SHA-256.
- Every source armature's posed bone matrices unchanged; maximum delta 0.
- All six input file hashes unchanged.
- All 12 matched front/quarter/rear alpha comparisons: maximum delta 0 bytes.
- Each dyed texture selects 4,518,907 cloth texels; non-cloth texels exact.
- Foot: 12 large after stills, 9 before stills, 6 native after renders.
- Mounted: 7 after stills and 3 before stills. Total 37 rendered PNGs.
- Native density: 20.55307408667557 pixels per source scene unit, inherited
  from the existing foot carrier. This is not an installed atlas.
- All five assembled review sheets opened and visually inspected, including
  blue/red/black, front/quarter/true side/rear, mounted and native-size proofs.

The pose/geometry checks establish preservation, not anatomical correctness.
Mounted anatomy, grip/contact and motion qualification remain as limited in the
R1 manifest. No new cloth simulation, joint-limit audit or all-action pass was
performed. In-game acceptance remains pending; no game was launched.

## Private outputs

Scratch round: `hospitaller-jerusalem-solid-r2/render-b`. Four packed `.blend`
candidates plus `receipt.json` and `pixel_checks.json` are retained there.
`render-a` is an incomplete first attempt, retained as diagnostic history: it
requested a raw texture name absent from the frozen source. The final recipe
reads the source material's actual packed diffuse image instead.

Downloads contains:

- `Jerusalem_Deep_Team_Solid_Cloak_R2.png`
- `Jerusalem_Deep_Team_Solid_Cloak_R2_All_Angles.png`
- `Jerusalem_Deep_Team_Solid_Cloak_R2_Before_After.png`
- `Jerusalem_Deep_Team_Mounted_R2.png`
- `Jerusalem_Deep_Team_Solid_Cloak_R2_Native.png`

Hashes are in manifest.json. Existing private donor and horse/tack provenance and
licence limitations from R1 remain; no downloaded source pixels or models are
redistributed in this round. Reverting means choosing the unchanged R1 scenes.
