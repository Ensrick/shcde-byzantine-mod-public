# Corrected scale outfit — armor colors and trim (R94)

The author's “Good enough” accepts the shown R93 static head/neck repair to
continue. It does not approve motion, other loadouts or game integration.
R93's native and review archive remain untouched; its limited acceptance is
recorded in `../design_r93/author_approval.json`.

This round stages and visually reviews the established material library on that
corrected scale outfit. It does not recreate the model or generate new textures.

| Finish | Established source |
| --- | --- |
| Warm dark metal | R8 original warm plate palette |
| Blue-grey | R32 palette retained by R89 |
| Dark ruddy red | R37's deeper red, retaining the 0.78 darkening |
| Muted brass | R36 desaturated brassy palette |
| Charcoal | Established R89 charcoal palette |

Each has both original R41 gold and silver trim. The ten sets cover the entire
rider scale suit and boots, matching horse body/neck/head armor and saddle
underlap, helmet, shield field/eagles, horse edging, sabre hilt and scabbard/rings,
and bow-case lip. The crown keeps its alternating armor/trim panels. The blade
stays steel. The original Nordwar wear, leather and PBR texture maps are retained;
no new ornament boundaries are painted over leather straps. Cloth and team-color
assignments remain unchanged.

## Reproduction

Use the frozen R93 native from `../design_r93/scene_receipt.json` and this private
repository. Headless Blender 4.4:

```powershell
./art/mameluke/design_r94/run.ps1 -Stage build -Tag UNIQUE_BUILD
./art/mameluke/design_r94/run.ps1 -Stage render -Tag UNIQUE_RENDER
```

Then run `compose.py` with the bundled Python. Source/native and output paths are
in `intake.json` and `scene_receipt.json`. Existing evidence is never overwritten;
use a new revision/output directory for a repeated experiment. Material switches
use the existing R89 `palettes.apply(registry, key)` helper, for example
`blue_grey_silver`. The packed native contains every retained material set.

`build.py` verifies the actual effective OBJECT material slot on all 20 bindings
per set, including curves that the older state helper omits. Saved/reopened
geometry, UVs, weights, normals, rigs/poses, action bank, attachment states,
original material graphs and packed textures are guarded against R93. This is a
preservation check, not a motion or appearance verdict.

Review cameras use the actual evaluated, face-bearing model points; every pair
shares the same camera and production hoplite-b lights. Ten complete mounted
views and ten armor close-ups show all colors; six ruddy opposite views check
rear coat, boots and saddle underlap. Ten additional 30-degree, 57.37 px/m color
proofs check readability at the established sprite density; they have no atlas,
shadow or team-mask output and are not installable sprites. All final native images and their composed
sheets must be opened before delivery. `review/index.html` is a local gallery
with the original PNGs and a finish/trim selector; it needs no server.

After author feedback that the pale background obscured the armor, run
`compose.py --theme dark`, followed by `finish_dark.py` using the bundled Python.
This creates `review_dark/index.html` and all comparison sheets on neutral dark
grey, using the exact same transparent PNGs. The native materials, lights and
rendered pixels do not change. Old evidence and the original ZIP remain intact.

The private detailed recurve bow is loaded **only while rendering**, under the
existing R74 prepared-file hashes, then the original bow is restored and only
datablocks introduced by that bow import are removed. Generic `gear_model` tags
are not used to identify ownership, since other inherited equipment has them.
Its mesh is never saved in the
native or distributed. The saved native still uses its original bow proxy.
This is inherited source policy; it does not reopen bow animation work.

The first render job completed all 36 PNGs but failed during global-tag cleanup
on an unrelated inherited helmet. Its script and failed logs are preserved.
`recover_render.py` verifies every completed PNG's hash and full decode, both
native/source disk hashes, and a fresh scoped bow swap/cleanup against the entire
loaded preservation snapshot. `render_recovery_receipt.json` distinguishes this
recovery from the original failed job; no scene was saved by either process.

## Review scope and remaining work

Author armor/trim appearance approval remains pending. The accepted R93 static
head/neck is protected. Original actions remain on the old rig; motion carrier
adaptation, all-action clearance, other team/horse/loadout combinations, mounted
bow-bank audit, sprite export and game integration remain open. No game, Steam,
desktop or shared Cataphract modification is part of this round.

Nordwar's *Fantasy scaled armor* remains CC BY 4.0:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Other assets retain their documented provenance. This is a private review,
not a public redistribution package.
