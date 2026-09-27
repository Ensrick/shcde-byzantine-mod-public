# Horse

The horse for the Cataphract (Knight carrier, [`CARRIER_KNIGHT.md`](../hoplite/CARRIER_KNIGHT.md)) and the
Border Rider (Horse Archer carrier, [`CARRIER_HORSE_ARCHER.md`](../hoplite/CARRIER_HORSE_ARCHER.md)).
It is Quaternius' CC0 horse. Source, licence and credit text are in [`SOURCES.md`](SOURCES.md).

For the four Bay/Black/IronGrey/Chestnut sprite variants and saved four-card
spawn selection, see [`COAT_VARIANTS.md`](COAT_VARIANTS.md).

| Item | Builder | Output | Review |
|---|---|---|---|
| 1. Source horse at real size | `build_horse.py` (on `assets/Horse.blend`), `review_source.py` (on the uniform-scale base) | `Horse_RealSize.blend`, `data/horse_source.json` | `review/source_sheet.png`, `review/source_game_timing_40fps.mp4` |
| 2. Gaits: walk, canter (derived), gallop, idle | `horse_gaits.py` (on `Horse_RealSize.blend`), `review_gaits.py` (on `Horse_Gaits.blend`) | `Horse_Gaits.blend`, `data/gaits.json` | `review/<gait>_sheet.png`, `review/<gait>_game_timing_40fps.mp4` |

## Gaits (item 2)

`Horse_Gaits.blend` holds the gait actions:
- `Horse_<Gait>`: one cycle of 32 samples evenly in time (frame k = sample k; frame 32 = frame 0);
- `Horse_<Gait>_Phases` and `Horse_<Gait>_X`: frame n = carrier phase n and its `x` in-between;
- `Horse_Idle_Phases`: frame n = phase n, 1-32.

The builder `horse_gaits.py` documents the method. In short:
- **Walk:** the source `Walk` (35 frames), a lateral four-beat.
- **Gallop:** the source `Gallop` as frames 0-17 (frame 18 set to frame 0). A transverse four-beat on the
  left lead, with one suspension.
- **Canter:** the pack has none, so it is **derived from the gallop**:
  - each leg's gallop motion is retimed to a three-beat canter on the left lead, beats a quarter cycle
    apart: right hind at phase 5.75; left hind with right fore at 9.75; left fore at 13.75;
  - the hind hooves are down 36 % of the cycle, the fore 30 %;
  - body, neck, head and tail come from the gallop, shifted +0.05 cycle, the offset that needs the least
    body dip.
- **Idle:** the source `Idle` as a 32-phase loop. The left fore stamps once and lands on the same spot.

Checks (`data/gaits.json`):
- **Planted hooves:** toe slip 0.0 mm, hoof bottom 0.0 mm off the ground. The source's planted hooves
  slid up to 162 mm.
- **Reach:** every leg reaches its hoof within 0.12 mm.
- **Ground:** no point goes below 1 mm above the ground.
- **Replay:** the written actions replay the computed poses exactly (0.0 mm).
- **Body dip:** the fore legs are nearly straight when standing, so the whole body dips a little where
  a fore hoof is far forward or back. The most is 35 mm in the walk, 51 mm in the canter and 60 mm in
  the gallop.

| Gait | Stride per cycle | At the 0.8 s cycle | Body dip, max / mean |
|---|---|---|---|
| Walk | 1.03 m | 1.29 m/s | 35 / 7.5 mm |
| Canter | 1.73 m | 2.16 m/s | 51 / 20 mm |
| Gallop | 2.13 m | 2.67 m/s | 60 / 14 mm |

The stride keeps the fore hooves' stances as long as the source's. Whether planted hooves stay still
in play depends on the unit's speed per cycle in the game, which is not measured yet
(CARRIER_KNIGHT.md, "Not resolved offline").

### Gaits on the carriers

| Gait | Frames | Cataphract (Knight: horse and rider in one sprite) | Border Rider (Horse Archer: horse and rider on two layers) |
|---|---|---|---|
| Walk | 16 + 16 `x` | Walk block, 0-127 / 720-847 + `x` | (none: the Horse Archer has one gait) |
| Canter | 16 + 16 `x` | Proposed for the gallop block, 128-255 / 848-975 + `x` (the ordinary move; the native art reads as a canter) | Proposed for the ride, 0-127 + `x`, and its legs-only copy for shooting while riding, 272-399 + `x` |
| Gallop | 16 + 16 `x` | The alternative for the gallop block | The alternative for the ride |
| Idle | 32 | (the Knight's idle, 384-479 / 1104-1207, comes with the rider) | The standing horse while the rider shoots, 944-1199: 32 phases at 4 updates each, looping 32 into 1. The mounted idle, 1200-1455, comes with the rider. |

- The author picks canter or gallop per unit.
- **Knight deaths:** block B (states 112-116, slots 1632-1823) is the one with the arrow. This is a
  known error in `CARRIER_KNIGHT.md`, which says neither block shows one. The deaths are not made yet.

## Conventions

- **Rendering:** the Hoplite's conventions (`art/hoplite/actions/README.md`):
  - Workbench, studio light;
  - the game camera (orthographic, 30 deg down) at 57.37 px/m, native facings 1 and 3;
  - a three-quarter view from the front right, 55 deg off the nose. The Hoplite's own 28 deg shows a
    horse almost head-on.
- **Game timing:** 40 updates per second. Both carriers play a 16-phase gait cycle (+16 `x`) in 32
  updates (0.8 s), so the movies show 32 samples per cycle, one update each.
- **Code:** `horse_common.py` holds the shared helpers (paths, gait measurements, renders).
  `sheet.py` composes a review sheet with Pillow.

## Rebuild

```powershell
pwsh -File art/horse/run_horse.ps1
```

`blender.ps1` runs each job:
- Blender 4.4, headless, at below-normal priority, one process at a time;
- `BLENDER_USER_RESOURCES` in `$env:CAVALRY_SCRATCH\blender_user` when that is set, else in
  `_work/blender_user`.
