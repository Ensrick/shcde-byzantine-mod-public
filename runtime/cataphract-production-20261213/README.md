# Cataphract variant render, production runner

Author decision 2026-12-13: the render hold is lifted, rendering may run while the
PC is in use, and Claude owns this export (it was Codex's).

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
