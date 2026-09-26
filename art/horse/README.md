# Horse

The horse for the Cataphract (Knight carrier, [`CARRIER_KNIGHT.md`](../hoplite/CARRIER_KNIGHT.md)) and the
Border Rider (Horse Archer carrier, [`CARRIER_HORSE_ARCHER.md`](../hoplite/CARRIER_HORSE_ARCHER.md)).
It is Quaternius' CC0 horse. Source, licence and credit text are in [`SOURCES.md`](SOURCES.md).

| Item | Builder | Output | Review |
|---|---|---|---|
| 1. Source horse at real size | `build_horse.py` (on `assets/Horse.blend`), `review_source.py` (on the uniform-scale base) | `Horse_RealSize.blend`, `data/horse_source.json` | `review/source_sheet.png`, `review/source_game_timing_40fps.mp4` |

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
