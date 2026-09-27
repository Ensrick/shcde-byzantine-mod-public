# Kenchoo Cataphract mount candidate

This is a private, isolated Cataphract art candidate. `cat_horse.py` loads the
Kenchoo body and both eyes from the ignored
`art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend`,
using its registered CC0 walk and canter actions. Despite that proof file's
name, the loader appends **no Naminoff gear**. The rider, helmet, weapons,
tack, long lamellar shell and skirt remain the existing B3 Cataphract work.
The Border Rider and the installed Cataphract are unaffected by these renders.

Kenchoo's [horse](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c)
is listed as **CC BY-NC-SA** and credits Sid Ahearne's CC BY basemesh. The
motion comes from Quaternius' CC0 horse. Source archives, the proof blend,
textures, renders and candidate atlases stay in ignored work folders. This
workflow is for local testing only; review the non-commercial/share-alike
terms and attribution before any distribution.

## Reproducible source

`cat_horse.frozen_common()` executes `cat_common.py` from git commit
`f7cb2e0398c97b33f2be745f20546af10d6e936c`. Before posing, the loader
checks the other Cataphract state modules against that commit. It hashes the
remaining live inputs (including the proof blend) once, then checks them again
**before each block**. If any input changes during a render, discard that raw
atlas and start again. The candidate's saddle and weapon calibration is cached
separately in `art/cataphract/b3/_work/kenchoo_ride_calibration.json`, keyed to
the proof blend and integration code; production `data/ride.json` is untouched.

## Native-size review

From the repository root, with Blender 4.4 and the local proof blend present:

```powershell
$blocks = @('walk_A', 'walk_B', 'gallop_A', 'gallop_B')
$keys = foreach ($block in $blocks) { foreach ($phase in @(0, 8)) { foreach ($facing in 0..7) { '{0}_p{1:00}_f{2}' -f $block, $phase, $facing } } }
$out = Join-Path (Get-Location).Path 'runtime/preview/out/cataphract_kenchoo_qa'
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python runtime/preview/tools/render_identity_sprites.py -- --unit cataphract_kenchoo --out $out --blocks @blocks --keys @keys
py -3.13 -B art/cataphract/b3/kenchoo_review.py
```

The comparison sheets are
`art/cataphract/b3/_work/kenchoo_native_compare_p00.png` and
`kenchoo_native_compare_p08.png`: both families, walk and canter, eight facings
at the game's 57.37 pixels/metre alongside the current Cataphract raw frames.
The existing `runtime/preview/out/cataphract/raw` frames must be present for
the sheet script. These sheets are review aids, not atlas inputs.

## Isolated atlas build

For a complete candidate, render ordinary states and deaths in separate
Blender processes. Use an absolute output path: Blender can resolve a relative
`--out` against its own working root rather than the shell's current folder.
Do not resume a partial render after editing a candidate input.

```powershell
$out = Join-Path (Get-Location).Path 'runtime/preview/out/cataphract_kenchoo'
$ordinary = @('walk_A','walk_B','gallop_A','gallop_B','idle_A','idle_B','celebrate_A','celebrate_B','melee_A','melee_B')
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python runtime/preview/tools/render_identity_sprites.py -- --unit cataphract_kenchoo --out $out --blocks @ordinary
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python runtime/preview/tools/render_identity_sprites.py -- --unit cataphract_kenchoo --out $out --blocks deathA deathB
pwsh -NoProfile -File art/cataphract/b3/build_kenchoo_atlas.ps1
py -3.13 -B art/cataphract/b3/make_kenchoo_atlas_sheet.py
```

The isolated pack script verifies all 2,080 raw frames and keeps the packed
result under `runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/body_knight/`.
The packer sets `manifest.unit` to `Cataphract` for an eventual controlled
promotion. It does not replace the current
`runtime/preview/out/identity_units/Cataphract/body_knight/` or install the
candidate into the game.
The sheet script reads the packed pages and slot table, then writes
`runtime/preview/out/cataphract_kenchoo/kenchoo_packed_native_qa.png` with
representative poses from all twelve blocks and every facing at one pixel per
atlas pixel.

## Gates and current limits

The installed Cataphract supports Bay, Black, IronGrey and Chestnut coats.
`art/horse/kenchoo_coats/` supplies private UV albedos for those four colours.
Its [direct-delta atlas recipe](../../horse/kenchoo_coats/DIRECT_DELTA_ATLAS.md)
renders each coat in the candidate poses and composes the complete atlases
from the approved 64-sample base. Before replacing an installed Cataphract,
all four Kenchoo coat atlases need the same slot table, geometry and team
masks, with the installer coat checks passing. A single candidate atlas is
only an art review.

The Kenchoo body proof has a rigid tail and concentrated foreleg/fetlock
stretch during the faster gaits. Its registered contact corrections cover
walk/canter/gallop, while the Cataphract's death states still use the inherited
CC0 `Death` action and need full native-size and in-game fit review. The
Kenchoo rider seat, stirrups and moving lamellar skirt also require visual
checks across all states before deployment.

## Final private-test acceptance

Once the base, four steel coats and four gold coats are present under the
isolated `runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/`
root, run the read-only acceptance from the repository root:

```powershell
py -3.13 -B art/cataphract/b3/check_kenchoo_candidate.py
```

It checks all 2,080 source-matched raw frames and direct coat passes, the base
and four steel page/slot/mask/alpha checks, all gold material-ID masks and
four gold pages, and each base-to-steel-to-gold manifest hash. Its negative
checks must reject a stale steel source hash and a gold manifest paired with
the wrong horse coat. The accepted candidate remains local and separate from
`runtime/preview/out/identity_units/Cataphract/`. Preserve that canonical
atlas in a verified workspace backup before any private-test promotion; the
installer and game launch are separate operations.
