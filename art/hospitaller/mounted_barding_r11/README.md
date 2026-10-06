# R11: Hospitaller on the Current Barding

**PROPOSED, static palette review.** The author asked for the missing Hospitaller
colors after positively reviewing R10. R10's shown static barding/print layout
is separately recorded as 3D-APPROVED; this new appearance has no verdict yet.
Baseline candidate: `95c360255ef63ed45c67cab1a71498634e5d2d82`.
R10 verdict record: `170ca661210181f59aff056342e67838c1f1072d`.

## Protected Sources

Private scenes and packed textures remain outside the repository. Logical
scratch names and SHA-256:

| Input | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r10/templar-c/templar_equal_crosses_r10.blend` | `b1d176b0a47432eca294e95146c75d634e2879f0a75800232d4098e9d29d25d6` |
| `hospitaller-team-colour-r4/final-black/ready/material-candidate.blend` | `ef4a9d00d01698fdefde7fba09a6a40ed447afd4f3d8af102624af5756655b26` |
| `hospitaller-team-colour-r4/final-colour/ready/material-candidate.blend` | `de2a505906e483a97c1bbf453c431f2656c4e022c7160f18bc974e4cd51fed3e` |

Palette: existing sibling `ranger-sprite-prototype/output/team-color-audit/native-palette.json`,
SHA-256 `f25e3821ce5d867f9b103d2a6ca7069ebc021372779a51e88de37a1e42e31ba0`.
It records renderer RGB, not a hardcoded player-ID mapping. Existing private
asset rights/provenance remain as in [R10](../mounted_barding_r10/README.md) and
linked source rounds. This is not all-CC0 or release-cleared; no new downloads,
third-party binaries, source textures or generated artwork are committed.

## Appearance Only

The three actual [approved R4](../team_colour_r4/README.md) rider materials are
appended, not replaced with R1's approximate mounted dye. Original diffuse
weave/wear, normal maps, roughness, matched cloth reflectance and the original
packed Hospitaller cross are retained. Explicit original UV routing avoids
accidentally using the later Jerusalem quarter layer for donor textures.

Nine protected visible objects get derived copies: rider body, mantle, cape,
shield, pennon, plain hood, seam lips, front and rear cloth. The original objects
and material slots remain as hidden checkpoints. All coordinates, faces,
weights, modifiers and rig pose are retained. Only materials and required
Emblem UV normalization change; other UV layers remain exact. The head stays
plain, without a cross. Saddle, blanket, horse, tack, stirrups and mail stay fixed.

R10's 0.36 m visible front/rear cross width is retained with the original
Hospitaller mask. Its foreground span is 1194/1280 = 0.9328125; equal-axis map
size is about 0.385930 m. The front/rear centers remain -0.615 / 0.3975 m Y and
0.865 m Z. Shield/pennon UVs similarly preserve their prior visible emblem span.
Back-wrap sentinel UVs stay outside the glyph; body/mantle print mappings are
the existing R4 originals, not remapped or screen-space overlays.

## Native Colors

Black uses R4's 0.13 sRGB neutral cloth, renderer RGB `[0.435,0.435,0.435]`.
Red uses R4's 0.26 neutral cloth, renderer RGB `[0.8,0.109,0.219]`.
The saved scenes contain the neutral material bank, mask nodes and native RGB
metadata. Correct colored previews/export require the paired render contract:

`sourceRGB * (1 - maskR + maskR * rendererTeamRGB)`

This is the existing approved R4 pixel-tint method, not tinting all materials or
using an arbitrary RGB multiplier in the physically based shader. Rider masks
reuse R4's cross-excluding garment signal; barding masks exclude the white glyph.
Plain hood/seam use full cloth coverage. White crosses, skin, metal and riding
tack are not intentionally assigned team tint. Anti-aliased edges retain partial
coverage. No claim of byte equivalence to differently posed on-foot/game images.

## Actual Checks

Both candidates are freshly reopened against the protected R10 source:

- 67 original mesh fingerprints exact; source world-transform and rig deltas 0.
- All 18 other visible objects, and all nine new copies' evaluated geometry,
  have zero drift. Source coordinates/weights/topology and non-emblem UVs exact.
- Emblem target UV error at most 0.0000001193; six explicit mask materials.
- Four flank emblems each test 29,127 foreground samples. Missing surface and
  side-ray saddle/blanket/tack occlusion counts all 0, maximum projection error
  0.000237 mm, minimum sampled ink-to-kit distance 20.073 mm.

The sampled probe is not exhaustive edge, containment, all-camera or motion
proof. Full layered-kit contacts, retained boot intersections, gait and cloth
bake remain unqualified. Bone lengths, anatomical limits, game-scale metal,
atlas slot budgets and live acceptance were not newly certified.

`compose.py` applies the native tint to nine paired views per team and checks
that alpha and every zero-mask RGB pixel stay exact. Independent final-PNG
checks reproduce the native formula exactly in all 18 views. All 16 matched
R10 camera alpha buffers are unchanged; the two new close views have no R10
baseline. These are scoped image checks, not a game-export mask acceptance.
R11 creates no atlas or install and does not launch the game, Steam or control
the desktop.

## Review and Reproduction

Blender 5.2, Cycles CUDA 64 samples, inherited sprite lighting/material flags,
Standard/None exposure 0. Same R10 cameras plus a closer mounted cloth view;
the latter crops the long lance but does not remove it. Full mounted quarters
retain the complete weapon and outfit. Only construction views hide rider
accessories, as before. Each candidate has nine beauties and nine mask images;
native tint makes nine colored PNGs. All sources remain preserved.

Final private directories: `hospitaller-mounted-barding-r11/{black-a,red-a}/`.
Downloads sheets: `Mounted_Hospitaller_R11_Palette.png`,
`Mounted_Hospitaller_R11_Turnaround.png`, `Mounted_Orders_R11_Comparison.png`.
The comparison reuses unchanged R10 Templar/Jerusalem native renders.
All three sheets were opened and visually inspected before sharing.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r11/inspect.py -- $R10Source $R4BlackSource $NewReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r11/build.py -- $R10Source $R4Source $Palette $NewOutput black
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r11/verify.py -- $R10Source $Candidate $NewReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r11/render.py -- $Candidate $NewRenderOutput
& $Python art/hospitaller/mounted_barding_r11/compose.py $R11Scratch $R10Scratch $Downloads $Font
& $Python art/hospitaller/mounted_barding_r11/audit_pixels.py $R11Scratch $R10Scratch $NewReport
```

Use `red` with the corresponding R4 color source; output paths must be fresh.

Local check correction: the first preservation test compared a newly hidden
Shield/Body/mantle/cape's stale local matrix against its formerly visible world
matrix (up to 1.969 m apparent error) even though rig delta was 0. The corrected
snapshot explicitly evaluates those same source objects in both files while
leaving their render visibility unchanged. Original world, rig and all new
evaluated surfaces then match exactly. No threshold was weakened and no pose or
geometry was edited. The failed diagnostic is retained privately.
