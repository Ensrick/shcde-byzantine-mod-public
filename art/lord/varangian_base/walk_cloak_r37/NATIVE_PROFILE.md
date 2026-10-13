# R37 internal damping trial

All fitted rest coordinates, UVs, fixed triangles, eight pin bindings, body/equipment
colliders, gravity, headwind2/no noise, cloth mass and stiffness are exact R36.
Only tension/compression/shear damping3→10 and bending damping0.1→2 change.
This tests a heavier-looking, less springy response without stiffening the mantle.
It is a combined visual tuning trial, not causal isolation or calibrated fabric.

The complete setup receipt records actual physical controls after assignment.
Every original equipped actor pose is verified at121 phases; raw cloth is never
filtered. The final actor is reopened from original R34 before cape replay is added.
Topology and pin checks run every native frame. Native count remains capped at961
frames/20minutes; exact121-sample window is preserved even if the loop is still open.

Native command: Blender4.4 --factory-startup -b exact R34 -t2 --python-exit-code1
--python this folder's build_native.py -- exact original input_bilinear_fixed_v1
fresh external walk_cloak_r37/damped_v1. No live game or visible Blender window.
