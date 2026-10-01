# Restored mounted hold, R3

Author rejected R2 on 2026-09-30: wrist bends in the wrong direction and elbow
looks anatomically impossible. R2 clearance and wrist numbers did not identify
the visible failure. Do not reuse its bow-arm calibration as a validated pose.

R3 removes the R2 bow translation, upright tilt and elbow swivel overrides.
It loads the unmodified R1 mounted hold from `data/mounted.json` on the shared
Kenchoo horse. This hold is procedural; the downloaded Warrior is a static
A-pose model and supplies no riding action. Restoring a checkpoint does not
certify its anatomy. Review front, true side and three-quarter arm closeups.
The shield is hidden for this diagnostic only; arm carry remains unfinished.
Finger poses, outfit geometry, horse, kit, materials and timing remain unchanged.

The original rider texture pack was never downloaded. `prepare_warrior.py`
explicitly substitutes flat sampled colors; UVs are retained. The original
`Textures.rar` and `Warrior.mtl` need download through the author's CGTrader
login. Do not claim these colors are restored source textures. When available,
map original material/UV regions to the prepared outfit, preserving team tint
and original geometry; compare fixed cameras before/after.

Headless review: run `restored_hold_r3.py` through the existing hidden runner,
using the uniform-scale source blend. Output under `review/restored_hold_r3/`.
Coverage: idle phase 1 only; four whole-unit stills and three arm closeups.
No shooting, full loop, sprite export or installation in this correction.
