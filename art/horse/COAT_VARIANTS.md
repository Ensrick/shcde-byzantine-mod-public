# Border Rider and Cataphract horse coats

The Border Rider and Cataphract each have four exact-unit horse appearances: Bay,
Black, IronGrey, and Chestnut. The Border Rider's horse and rider occupy separate
sprite layers; only its horse layer is recoloured. The Cataphract's horse and
rider share `body_knight`, so its material-ID pass isolates the exposed horse
coat underneath the rider and barding. The source horse is Quaternius' CC0
Ultimate Animated Animals horse; see [SOURCES.md](SOURCES.md) and the vendored
`assets/LICENSE_UltimateAnimatedAnimals.txt`.

## Rebuild the art

Run from the repository root with Blender 4.4, PowerShell 7, Python 3.13,
Pillow, and NumPy. The scripts run Blender headlessly on one below-normal
thread, leave the source `.blend` files unchanged, and never start the game.

1. Build the underlying Border Rider *shadowed* horse atlas as documented in
   [SHADOW_GEOMETRY.md](../border_rider/SHADOW_GEOMETRY.md). The coat builder
   reads `art/border_rider/_work/private_atlas_shadowed/horse`; a pre-shadow
   atlas would tint the ground silhouette.
2. Build the Cataphract base atlas at
   `runtime/preview/out/identity_units/Cataphract/body_knight` using the
   Cataphract commands in
   [INTEGRATION_CLAUDE_UNITS.md](../../runtime/preview/INTEGRATION_CLAUDE_UNITS.md#rebuilding).
3. Generate the matching material-ID frames and four atlases:

```powershell
pwsh -NoProfile -File art/horse/run_coat_masks.ps1 -Unit Border
pwsh -NoProfile -File art/horse/run_coat_masks.ps1 -Unit Cat

py -3.13 art/horse/recolor_coat.py build `
  --unit border `
  --base art/border_rider/_work/private_atlas_shadowed/horse `
  --mask-root art/border_rider/_work/coat_masks `
  --out runtime/preview/out/units/BorderRider/coats

py -3.13 art/horse/recolor_coat.py build `
  --unit cat `
  --base runtime/preview/out/identity_units/Cataphract/body_knight `
  --mask-root runtime/preview/out/cataphract/coat_masks `
  --out runtime/preview/out/identity_units/Cataphract/coats

py -3.13 art/horse/check_coat_atlases.py
py -3.13 art/horse/build_coat_review.py
dotnet run --project runtime/shared/checks/HorseCoatChecks.csproj -c Release
pwsh -NoProfile -File runtime/units/install.ps1 -DryRun
```

The Border mask pass renders **1,552** frames and the Cataphract pass **2,080**.
The source `.blend` files and poses are those of the existing sprite pipeline;
the mask uses the *same camera, frame, facing, and slot* as each beauty frame.
Each explicit mask run overwrites its prior ID frames so later model, pose, or
camera edits cannot silently reuse stale masks.
`coat_mask.py` marks `Main`, `Main_Dark`, and `Main_Light` with separate RGB
IDs. Lower-leg polygons are selected from the four `*LowerLeg.*` vertex groups
and given a fourth ID. All other materials render black in the ID pass. This
keeps manes, tails, hooves, bridles, rider, weapon, and barding untouched. The
lower-leg palette makes Bay's legs dark; IronGrey remains a mid-grey rather than
white. The three source tone bands and existing light/shadow detail are retained
by `recolor_coat.py`'s per-channel albedo ratios.

The atlas checker verifies every page hash, identical `frames.tsv`, identical
team mask bytes, identical alpha silhouette, and different colour pixels for
each coat. The final preview is
[`review/final_coats_native_atlas.png`](review/final_coats_native_atlas.png).
`runtime/preview/out` and the intermediate `_work` directories are generated
and Git-ignored; rebuild them with the commands above before a fresh install.
The Border Rider base atlas in `runtime/preview/out/units/BorderRider` must
also be the shadowed atlas (copy the six files from the shadowed source as in
SHADOW_GEOMETRY.md) before running Preview's preflight or installer. The
Cataphract base atlas and both sets of four coats are then packaged by their
respective installers. The installers require an all-four set and verify every
planned file hash; `runtime/units/install.ps1 -DryRun` does not change the game.

## Unit identity and saved selection

Each plugin keeps its own four-card shuffled bag *per player* and unit type.
One spawned exact Border Rider or exact Cataphract draws one card. All four
coats occur once before that player's bag is reshuffled. Duplicate placement
or purchase receipts for the same global unit ID return its assigned coat
without consuming another card. Editor placements and paid Imperial Garrison
reservations use the same rule. Ordinary Horse Archers and Knights are never
tagged or recoloured. The editor placement ghost uses Bay before a global ID
exists.

The coat by exact global ID and each partially consumed bag are saved in
`ByzantinePreview.BorderRiderHorseCoats` and
`ByzantineUnits.CataphractHorseCoats` respectively. On load, the same live unit
keeps its coat, and the next recruitment continues the saved bag. Deleting a
unit removes its coat assignment. Maps saved before these keys existed render
their existing tagged cavalry as Bay; new spawns start a fresh four-card bag.
Malformed coat data is discarded and falls back to Bay rather than applying a
coat to an unrelated native unit.

The art and save format are checked offline. Visual behavior in the game,
including editor placement, Garrison recruitment, four-spawn cycles, and
save/reload, still needs a game QA pass after installation.
