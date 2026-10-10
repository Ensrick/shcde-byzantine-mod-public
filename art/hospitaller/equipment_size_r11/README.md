# Equipment R11, Partial Review

Author requests larger Heater2 and both kites, a10-percent axial sword reduction
without shrinking its width, and an additional inward sword-arm adjustment.

The clean candidate retains the exact R10 rest and cloth. Extra arm tuck is
**UNFINISHED**, not promoted after the failed native/cloth trials described in
FAILURE_REVIEW.md. This package does not close X-ORDERS-03.

## Geometry Scope

- Source scene: `rest-arm-tuck-r10-20261009/candidate_e/rest_arm_tuck_r10.blend`,
  SHA256 `216ebbbc0e2fd75e4328ce02d84280b28004f4f810f7c430e4acb915494b196c`.
- Blade:57 source vertices; physical axis local-X. Contract to0.90 about the
  blade root. Every Y/Z coordinate is identical; UVs/materials remain copied.
  Guard, dark grip, D octagonal pommel and hand-relative mounts stay unchanged.
- Heater2 (`medieval_heater`), Crusader kite and triangular kite:1.15 uniform
  board enlargement around their world-space upper-edge center. Preserve the
  upper edge before bounded front stand-off; refit the12 board-back support
  ends, retaining actual palm handle/forearm strap mounts and paint identity.
- Heater1 (`templar_heater`), arm/body/fingers, mantle/cloak, rig-rest data,
  native constraints/IK ranges, images/materials and original curve sets stay
  protected. No sprite/runtime/install/game/desktop changes.

These downloaded human-authored equipment sources retain the R4 provenance
and private-only rights status. Old AI-modified poses are preservation checkpoints,
not quality references or proof of natural anatomy.

## Reproduction

From repository root, using Blender5.2 headlessly and a fresh output directory:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background -t 2 --python-exit-code 1 --python art/hospitaller/equipment_size_r11/build.py -- --out <fresh-candidate-folder>
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background -t 2 --python-exit-code 1 --python art/hospitaller/rest_cloth_shields_r9/render.py -- --source <candidate>/equipment_size_r11.blend --out <fresh-views-folder>
```

`compose.py` reads the exact native red palette and fixed32-sample lighting,
publishes seven immutable Downloads PNGs, verifies their pixels/readback hashes,
and compares with the actual R10 camera-matched renders. `record.py` rejects
stale/missing coverage and records the unfinished arm request. `test_record.py`
uses the real receipt as positive fixture with explicit invalid-receipt mutations.
Those mutations are gate tests, not independent geometry simulations.

## Coverage

The receipt requires five reopened fractional **static** phases and all four
active shield selections, actual equipped surfaces and nonempty arm/torso
selections, original native limits and rigid mounts, protected source identity
hashes and original curve-coordinate signatures. Native wrist-roll refusal and
exact rollback are tested separately. Native-lit front/right/diagonal/left/back
renders are required for visual review. Full moving cloth, actions, alternate
strap comfort, author appearance approval, sprite output and game are not proved.

Inherited back-cloak/body debt remains open. No trial garment is published.
All reported checks are a single-agent self-audit, not independent review.

## Process Lesson

An inward arm edit affects the hanging cloth as well as the joints. A native
joint pass is not a cloth-clearance pass. Repeated rigid angle corrections did
not solve the fixed-cloak contact; directional local fitting also introduced
new contacts. Keep those trials unpromoted, preserve the exact source, and
separate a clean equipment preview from the still-unfinished arm/cloth fitting.
