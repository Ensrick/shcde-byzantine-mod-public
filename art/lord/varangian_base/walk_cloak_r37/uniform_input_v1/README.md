# R37 fitted cape input with more balanced vertex areas

This prepares only the rest input and static geometry gates. It does not simulate
cloth, save a Lord scene, render sprites, or establish that the cape has weight.
The source is the approved R34 scene; the original fitted dense18 rest input is
used without refitting, flattening rows, or changing the actor.

The new grid is **88 rows × 37 columns**: the original upper 18 intervals and all
37 columns stay unchanged; each lower interval is divided into three. The original
1,554 fitted knots, all original per-face UV corners/seams, and all eight first-row
attachment points stay exact. A fixed oriented corner-0-to-2 diagonal is required
before Cloth and before the final 2 mm Solidify modifier. The regional lumped rest
triangle areas are closer in size; this is a measured discretization change,
not proof of the cause of bounce or a calibrated textile model.

| Diagnostic | Failed R36 upper refinement | New R37 lower refinement |
|---|---:|---:|
| Grid | 60 × 73 | 88 × 37 |
| Vertices / quads / fixed triangles | 4,380 / 4,248 / 8,496 | 3,256 / 3,132 / 6,264 |
| Interior lower / upper mean lumped area | 6.1839 | 1.0244 |
| Aggregate solver mass | 2.6825 kg | 2.6825 kg |
| Equal solver vertex mass | 0.0006124429 kg | 0.0008238636 kg |

The upper edge maximum returns to the original fitted density: 52.24 mm, versus
26.12 mm in the failed R36 upper refinement. Lower maximum is 76.68 mm. Different
fixed triangulation of bilinear non-planar patches gives a small area difference;
the claim is exact original knots/UV corners and the same fitted bilinear surface,
not byte-identical triangle interiors across different tessellations.

Output authority:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1`.
`INPUT_FREEZE.json` binds exact hashes; `STATIC_INPUT_GATE.json` is the immutable
copy of its actual gate and `AREA_METRICS.json` its complete numerical diagnostic.

Static gate result: **PASS** at original source phase 240, with zero complete
base-sheet crossing pairs and zero actual 2 mm shell crossing pairs against all
34 equipped surfaces. All copied body/equipment world-coordinate/topology arrays
were read back exactly from a freshly opened R34 scene. Actual shell: 6,512
vertices and 13,020 triangles, including both 12,528 sheet triangles and all 492
rim triangles. No neck, clasp, pin, shoulder, or other contact exemptions.

`INPUT_GUARD_PROBES.json` records 13 narrow expected refusals and a positive
upper-row-18-to-19 boundary crossing rejection. The fixed-connectivity checker
ignores triangle-list order and cyclic vertex rotations only; it rejects changed
diagonals, winding, missing triangles, and duplicated triangles.

## Reproduction

Commands use a **fresh nonexistent output directory**. All existing evidence is
immutable; change the example destination for another attempt, and adapt the
test input identity in a new scoped test rather than overwrite this recipe.

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/walk_cloak_r37/uniform_input_v1/prepare_input.py C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background 'C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend' --python-exit-code 1 --python art/lord/varangian_base/walk_cloak_r37/uniform_input_v1/check_input.py -- C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/walk_cloak_r37/uniform_input_v1/test_input_guards.py
```

The existing gate is an inclusive two-sided segment/triangle crossing predicate,
not a coplanar or closed-volume test. This static input gate does not test
self-contact, moving cloth, fractional body contact, cloth continuity, drape,
cloth weight, other actions, or author acceptance. Those remain separate gates.
The input-only Blender invocation completed in six seconds; its log preserves
an unrelated pre-existing Bitsquid add-on `uvicorn` import warning. The gate
itself passed after actual geometry readback; no add-on or environment was edited.

The native and media owners import `contact_gate_uniform.py` and
`fixed_triangle_connectivity.py` by frozen hash. Their API retains `R36_PINS`
as a compatibility alias, with `R37_PINS` identical to the original eight IDs.
The explicit pin remap is identity because columns remain 37; the original
121 spine transforms, local attachment coordinates and target arrays are exact.
