# Cataphract variant render, production runner

Author decision 2026-12-13: the render hold is lifted and Claude owns this export (it was
Codex's). Since the machine rule of 2026-12-14 (global CLAUDE.md, CPU and RAM limits) it runs
only while the author is away from the PC (15 minutes without input), through
`repos/.machine-limits/limits.py`, and ends within 40 seconds when they return.

`run.py` renders the 17 actions of `art/cataphract/production/full_variants_20261028/inputs.json`
(1,504 frames, 80 streams each) into `_work/cataphract-full-variants-20261028/production_20261213`.
`worker.py` is the Blender side. It drives the existing renderer in
`runtime/cataphract-fast-export-20261102` unchanged, without its one-use approval files.

    py -3 runtime/cataphract-production-20261213/run.py --ref HEAD

Progress is saved after every frame. Create `STOP` in the bank folder to stop; delete it
and run the same command to resume. Limits are at the top of `run.py`.

The older renderer's output stays untouched in `bank_measured_pilot_1`. Accepted difference
from it: single pixels at armour edges, caused by 1 mm depth rounding. Codex's check wanted
bit-exact masks. Here each action is compared by size of difference and by eye.

## Fixes on top of the frozen variant code (2026-12-14)

- **Death canvas 640 instead of 512.** A falling shield reached the edge of the 512 canvas and stopped the
  render. Same scale and ground point, 64 more pixels on every side. Frames matched the 512 ones.
- **Horse armour in walk and canter.** Those scenes show cloth-simulated copies (`R50_Physics_...`) of the
  front and rear armour. The variant code knew only the original names, so every look kept steel scale there
  and would have changed armour when it started moving. `worker.py` now styles the copies too. The older
  bank `bank_measured_pilot_1` (mace_walk, lance_walk) has this defect: do not seed from it again (`seed.py`).

## After the render

`py -3 close.py` seals the bank. Then `runtime/cataphract-test/full-variants-v1/release.py verify`, `package`
and `install`, with the qualification from `build_candidate.py`. The bank is about 40 GB: fine for a local
test, too large to release. It needs a smaller packed format first.
