# Separate air-drag trial

The initial internal-damping trial does not establish improved weight: first-cycle
fore/aft/vertical movement remains high and later-cycle settling is still being
measured. The complete damping trial stays unchanged and separate.

Blender4.4 structural damping acts on relative edge motion; angular damping acts
on local face/edge motion. A broadly coherent lower-panel swing can therefore
persist. Per-vertex air drag addresses that motion directly. This physical-path
explanation is from version-pinned primary implementation, not proof that the
candidate will look natural.

This separate trial changes only air_damping1→1.5 from exact R36. It retains
structural damping3, bending damping0.1, stiffness22/0.006, aggregate solver
mass2.6825, headwind2/noise0, all fitted rest/pins/UVs/fixed topology/colliders and
original actor. Raw samples are not filtered. Actual profile fields are recorded.

Native output: external walk_cloak_r37/air_drag_v1, separate dispatcher logs.
Only the better fully reviewed trial can be offered; neither metric nor the
presence of a native save establishes author acceptance or seamless cloth.
