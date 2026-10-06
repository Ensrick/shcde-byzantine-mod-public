# R9: Quarter-Turned Irons and Refitted Barding Prints

**PROPOSED. Static fitting review; author verdict pending.** Implements
[DESIGN.md](DESIGN.md), not full boot fit, animation or installation acceptance.
Baseline commit: `91d0388341f123145d0d7883f76e406c98f40480`.

## Protected Inputs and Parts

Private scratch sources are never overwritten or committed:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r8/templar-a/templar_clean_harness_r8.blend` | `8623acd8a4d8190c7f87ba77a0e9bc2944ab65df922c9c0d9e0fab14e91bae88` |
| `hospitaller-mounted-barding-r8/jerusalem-a/jerusalem_clean_harness_r8.blend` | `c2bc146e1b8f9caa45951819f5f5af0ce47e1ae6355797ee92420131859c30d1` |

Final candidates: logical scratch root
`hospitaller-mounted-barding-r9/{templar-b,jerusalem-b}/`, each containing Blend,
build receipt, verification and twelve Cycles views. Final Templar verification
is `verify-b.json`; Jerusalem is `verify.json`. Hashes are in `manifest.json`.
All 62 original mesh datablocks remain unchanged; three derived copies replace
only the visible riding tack and front/rear cloth. R8 is a preservation checkpoint,
not a quality benchmark. Existing human-authored horse/tack and purchased rider
provenance and restrictions remain as documented in [R8](../mounted_barding_r8/README.md)
and linked rounds. This private composite is not all-CC0 or release-cleared.
No new downloaded models, textures or generated images were used.

Horse metre frame: forward -Y, left +X, up Z. `inspect.py` identifies the actual
iron islands within `Crusader R8 | bridle reins girth and stirrups only`:
IDs 3226 (right) and 3412 (left), 186 used points each. The hanging leather islands
3598/3798, 200 points each, are separate and protected. Existing mixed Body/Torso
horse weights are retained, not described as correct gait bindings.

## Bounded Edits

- `Crusader R9 | quarter-turned stirrup irons`: right +90 degrees, left -90 degrees
  around world Z through each upper seat. The pivot is the mean of the original
  top 8 mm band, not the saddle origin. Mirrored turns face the openings toward
  the boots without turning the leathers. Only 372 control coordinates change;
  dimensions, topology, UVs, materials, deform weights and 7,116 other points stay
  fixed. No rider feet or joints are moved to disguise a poor fit.
- `Crusader R9 | front cloth with refitted flank prints`: a fresh Emblem UV
  projection on the current bound standing surface, with the thickness modifier
  temporarily disabled only while reading reference points. UV box centre
  Y -0.630 m, Z 0.865 m, equal 0.340 m horizontal/vertical dimensions. The original
  image and pigments are retained; this is a reversible UV remap, not a new render
  painted over the sprite. The texture's actual glyph can have internal margins.
- `Crusader R9 | rear cloth with refitted flank prints`: centre Y 0.420 m,
  Z 0.865 m, equal 0.290 m UV box axes. The existing connected back wrap remains
  excluded from the emblem; all 2,016 added back faces keep the off-image UV.
  Front/rear Jerusalem quarter UVs are recentered with their crosses so the
  white/team counterchange still meets at the emblem. Existing quarter scale,
  Fabric UV weave, material nodes and deep game-native red/blue dyes are unchanged.

These dimensions are proposed implementation choices, not author-approved targets.
The cloth shape, front clasps, tail opening, saddle/blanket, bridle/reins/girth,
rider anatomy, weapons, pose and source maps remain unchanged. No motion bake.

## Actual Verification

Both saved styles are freshly reopened against R8. `verify.py` independently
checks preservation, exact iron target coordinates and sampled print coverage.

| Check | Both styles |
|---|---|
| Original coordinate/face/UV/weight/material fingerprints exact | 62 meshes |
| Original world-transform maximum delta | 0.0000001192 m, allowed <0.000001 m |
| Rig rest/pose/scale delta | 0 |
| Other visible objects / evaluated coordinate drift | 24 / 0 |
| Unrotated tack points / coordinate delta | 7,116 / 0 |
| Both iron target-coordinate errors | 0 |
| Derived cloth control/evaluated geometry and Fabric UV | Exact / 0 drift |
| Iron vs horse, front cloth, rear cloth | All six counts 0 |
| Right iron / rider Body, R8 -> R9 | 70 -> 54, unresolved |
| Left iron / rider Body, R8 -> R9 | 74 -> 26, unresolved |

The print probe samples the packed glyph every fourth pixel above 0.5, locates
its actual posed triangle independently on each flank through a UV-space BVH,
then compares physical Y/Z to the intended square projection. Kit occlusion uses
side rays against the saddle, blanket and full visible riding tack; nearest kit
distance is also measured. This is static sampled evidence, not exhaustive
anti-aliased edge, containment, physical-contact or all-camera certification.

| Print measurement | Templar | Jerusalem |
|---|---|---|
| Samples per emblem per flank | 3,678 | 3,443 |
| R8 front maximum projection deviation | 51.471 mm | 63.325 mm |
| R8 front kit-occluded samples, right / left | 446 / 448 | 167 / 171 |
| R8 rear missing surface samples, each flank | 231 | 188 |
| R8 rear kit-occluded samples, each flank | 42 | 28 |
| R9 missing / kit-occluded samples, all four emblems | All 0 / 0 | All 0 / 0 |
| R9 maximum projection error | 0.000211 mm | 0.000212 mm |
| R9 minimum sampled glyph-to-kit distance | 59.547 mm | 103.268 mm |

Boot/iron crossings are reduced, not waived as passes or a certified foot
enclosure. Inherited hood/forepart and retained tack/saddle contacts from prior
rounds were not remeasured. Gait deformation, cloth simulation, full layered-tack
fit and unit acceptance remain unqualified. No sprites, installation, Steam or
desktop actions occurred. Author review of the visible static result is pending.

## Review and Reproduction

Headless Blender 5.2, Cycles CUDA 64 samples, inherited sprite lighting/materials,
Standard/None exposure 0, transparent PNG. `render.py` reuses R8's seven matched
views, adds a true side print detail and four boot close-ups. Full mounted views
retain cape/mantle. Only the boot diagnostic views hide them, explicitly labeled;
original source visibility is restored first, never enabling hidden checkpoints.
The first trial's cloak-obstructed boot views were rejected and retained privately.

Five Downloads sheets were opened and inspected: `Mounted_Crusader_Barding_R9_`
`Barding.png`, `Comparison.png`, `Stirrups.png`, `Turnaround.png`, `Mounted.png`.
They include both styles, matched R8/R9 print and boot comparisons, both sides,
front/rear/quarter and full rider views. Composition arranges native renders only.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r9/inspect.py -- $R8Source $NewInspectionReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r9/build.py -- $R8Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r9/verify.py -- $R8Source $Candidate $Report
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r9/render.py -- $Candidate $NewRenderOutput
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r9/render.py -- $R8Source $NewBaselineOutput
& $Python art/hospitaller/mounted_barding_r9/compose.py $R9Scratch $Downloads $Font
```

Use `jerusalem` with its corresponding source. Build/render/inspection paths must
be new. Composition expects `templar-b`/`jerusalem-b` render folders and `baseline`.

Trial A used front centre Y -0.655 m. The render seemed complete, but 136 Templar
samples per flank spilled beyond the leading side-panel edge (U 0.001..0.030).
The strict coverage check rejected it. B moves that centre back 25 mm without
changing the square size; all sampled coverage/occlusion checks then pass. Earlier
candidates and the failed probe are retained, not overwritten or called accepted.

Local lesson: refit print UVs on the actual evaluated garment after geometry
fitting, test full glyph support separately from warp and saddle occlusion, and
inspect boots with covering fabric hidden only for a named diagnostic render.
Correct rotations and clean print samples do not establish complete riding fit.
