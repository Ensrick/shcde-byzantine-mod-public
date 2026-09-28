# Cataphract gold lamellar

The rare gold finish changes the rider's light and dark Sol lamellar plates,
the plates in the horse's barding and skirt, and (since 2026-09-27,
`HELMET_GOLD`) the helmet's metal: its steel and its scale aventail. The
plate-row lines and leather hem stay dark. Mail, horse coat, weapon, lance
pennant, team-colour plume, shadow, and any shield remain untouched. The finish is independent
of the four horse coats and the mace/lance families. It is art only; the unit
selector decides which Cataphract receives gold.

The [Kenchoo native-scale review](review/kenchoo_steel_gold_native_families.png)
shows two facings of each weapon family from the finalized 2,080-frame source.
Each sprite pixel is one game pixel. The gold is
a warm, muted hue near the existing plate brightness, with the original plate
shading retained. A 1:1 image makes the heavier barding read gold without
turning the rider's helmet or mail gold.
The [four-coat review](review/steel_gold_four_coats_native.png) uses finished
packed sprites to show both weapons across every horse colour, with their
ground shadows. Regenerate it with `build_coat_review.py --coats <coat source>
--masks <lamellar mask root> --out <review path>`.
The [final Kenchoo four-coat review](review/kenchoo_steel_gold_four_coats_native.png)
shows the selected horse model at 1:1 pixel scale. All eight displayed gold
sprites were checked byte-for-byte against the final packed gold atlases.

## Why a material-ID pass

Both weapon families and all four horse coats share the same meshes, poses,
camera, and sprite slot table. Rerendering 8 full Cycles atlases would repeat
2,080 expensive frames per finish/coat combination. Instead,
`material_mask.py` renders three flat Workbench IDs at the exact sprite camera:
red = `Sol_Lamellar_Light`, green = `Sol_Lamellar_Dark`, blue =
`cat_barding_1`. Every other visible surface is black and still occludes the
plates. The in-memory ID materials never change the source `.blend`.
`recolor_lamellar.py` then uses those IDs on each finished horse-coat atlas,
preserves each pixel's brightness, and copies sprite alpha and team masks byte
for byte. Every pixel with nonzero red team-mask coverage also keeps its exact
steel RGB, including antialiased plate/cloth boundaries. Its output lives beside
the steel coats at
`<selected Cataphract source>/gold/coats/{Bay,Black,IronGrey,Chestnut}/body_knight`.
The base atlas and its four steel coats are read only.

## Build after the chosen horse is final

Use Blender 4.4, Python 3.13 with NumPy and Pillow, and PowerShell 7. From the
repository root, with the selected candidate's **full** 2,080 raw frames,
base atlas and four horse-coat atlases already built:

```powershell
# For the current Quaternius production source:
pwsh -NoProfile -File art/cataphract/lamellar/run_lamellar_masks.ps1
py -3.13 art/cataphract/lamellar/check_lamellar_masks.py `
  --raw runtime/preview/out/cataphract/raw `
  --masks runtime/preview/out/cataphract/lamellar_masks
py -3.13 art/cataphract/lamellar/recolor_lamellar.py build `
  --coats runtime/preview/out/identity_units/Cataphract/coats `
  --raw runtime/preview/out/cataphract/raw `
  --mask-root runtime/preview/out/cataphract/lamellar_masks `
  --out runtime/preview/out/identity_units/Cataphract/gold/coats
py -3.13 art/cataphract/lamellar/check_gold_atlases.py `
  --coats runtime/preview/out/identity_units/Cataphract/coats `
  --gold runtime/preview/out/identity_units/Cataphract/gold/coats
```

For the Kenchoo mount candidate, pass `-UnitModule unit_cataphract_kenchoo`
to the PowerShell mask command, and use `cataphract_kenchoo` for the raw and
mask roots. Its isolated atlas is normalized as Cataphract under
`runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/`, with
`coats` and `gold/coats` as siblings of `body_knight`. The composer accepts
the candidate raw unit name with that normalized atlas:

```powershell
pwsh -NoProfile -File art/cataphract/lamellar/run_lamellar_masks.ps1 `
  -UnitModule unit_cataphract_kenchoo
py -3.13 art/cataphract/lamellar/check_lamellar_masks.py `
  --raw runtime/preview/out/cataphract_kenchoo/raw `
  --masks runtime/preview/out/cataphract_kenchoo/lamellar_masks
py -3.13 art/cataphract/lamellar/recolor_lamellar.py build `
  --coats runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/coats `
  --raw runtime/preview/out/cataphract_kenchoo/raw `
  --mask-root runtime/preview/out/cataphract_kenchoo/lamellar_masks `
  --out runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/gold/coats
py -3.13 art/cataphract/lamellar/check_gold_atlases.py `
  --coats runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/coats `
  --gold runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/gold/coats
```

The composer verifies the exact `frames.json` SHA of every mask block,
the hashes of the material-ID and rendering scripts, checks all 2,080 mask
files and the raw frames' recorded blend and unit-module hashes before writing,
and works with either candidate. Re-run the mask pass
whenever the selected model, poses, source frame records, camera, or mask
recipe changes; an old pass is rejected by the compositor. Each gold manifest
records the SHA256 of its source steel manifest and the exact material-ID,
mask-renderer, and recolor scripts. Script hashes normalize CRLF to LF so
they match a clean Git export on Windows and other platforms. The checker
rejects stale or copied steel
art even if it sits under `gold/coats`; it also requires every steel coat to
point at the sibling selected base atlas.
The material-mask checker can also validate one sealed block before the full
render finishes: add `--blocks deathA` (or another block name).
Both family A mace and family B lance slots are inside each gold atlas, with
their existing shared death slots.

The checker verifies all four atlas manifests and page hashes, 2,080 unchanged
slot rows, both weapon families, byte-identical team masks, identical alpha,
exact RGB under team-mask coverage, visible gold RGB changes, and four distinct
horse coats. The generated atlases
and the in-between material IDs are ignored by Git. The current source has
shared mace death animations, including for the lance family; separate lance
death art is a separate animation task.

## Changes (cataphract-helper, 2026-09-27)

Our side took over the Cataphract's fixes on the installed Kenchoo build (the
author: "Make the fixes, get them ready"). Each is a small option, not a
rewrite; rebuild the atlases after any of them.

- **The barding's room on the Kenchoo horse** (the author: "the armor on the
  backside, seems to clip with the new horse model, we may need to give the
  armor more space"). `runtime/preview/tools/unit_cataphract_kenchoo.py`:
  `KENCHOO_BARDING_ROOM = True` installs
  `art/cataphract/b3/kenchoo_barding.py` after `cat_horse.install`, and adds
  it to the frozen inputs. On the Kenchoo body the B3 shell hid inside the
  horse over the haunches and the croup (its outer skin is weighted to bones
  `build_barding` leaves out, the body is 24 overlapping pieces, and its
  normals point inward in patches), and in the gallop the thighs swung through
  the shell and the rear skirt panels. The Kenchoo shell now covers the outer
  skin, 2 cm off it, kept clear of the posed body; the skirt's top line sits
  outside it and its panels swing clear of the legs. `cat_common`, the pinned
  source and the production Quaternius Cataphract are unchanged. The shell's
  mask pass is unaffected: it keeps its `cat_barding_1` plates. The same
  option has his legs ride outside the barding (stirrups 10 cm wider, knees
  further out, the weapons recalibrated for them in
  `art/cataphract/b3/_work/kenchoo_room_calibration.json`), and where a leg
  or the horse still presses through it (the melee's standing blows, the
  deaths) the barding's faces there are left out for that frame.
- **The gold helmet's tone**: checked for clipping to yellow. On a walk frame
  6.9 % of the gilded helmet's pixels clip in red (the plates: 36.6 %), so the
  helmet shares the plates' tone and needs no fourth ID.
- **Gold helmets on the gold variants** (the author: "The helmets on the gold
  lamellar cataphracts are not gold"). The rule was `material_mask.IDS`: only
  the two rider lamellar materials and `cat_barding_1` had IDs, and
  `blacken_late_materials()` blacked out everything else, the helmet's
  `Cataphract_Helmet_Steel` and `Cataphract_Helmet_Scales` among it.
  `HELMET_GOLD = True` in `material_mask.py` gives both helmet materials the
  light plates' red ID, and `recolor_lamellar.IDS` (its own `HELMET_GOLD`,
  which must match; `check_lamellar_masks.py` compares them) lists them, so
  `colourize` gilds the helmet with the plates' tone. The plume stays exact
  under the team-mask rule. The recipe hashes change: render the ID pass again
  and rebuild the four gold atlases.
- **The team cloak and the long teardrop shield on the Kenchoo build** (the
  author's, reviewed on `art/cataphract/b3/cloak/review/cat_cloak_review.png`).
  `unit_cataphract_kenchoo.py`: `CLOAK_AND_SHIELD = True` composes
  `unit_cataphract_cloak.CloakShield` onto the Kenchoo posing (in Blender only;
  the packer's system Python still reads just the plan), adds the cloak and
  shield sources and the prepared shield to the frozen inputs, and caches each
  group's cloth in `runtime/preview/out/cataphract_kenchoo/cloth_cache/`, so
  the beauty, coat and gold-ID passes render the same cloak. In the ID pass
  both are black occluders: the gold leaves them as they are.
