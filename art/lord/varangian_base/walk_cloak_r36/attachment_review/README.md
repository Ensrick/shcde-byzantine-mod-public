# R36 independent attachment contact check

This folder is owned by the independent attachment reviewer. It changes no
R34 or R35 data and performs no Blender solve, render, native scene save or game
operation. `contact_gate.py` imports only the frozen, SHA-bound R32 actual
triangle intersection predicate. Body broadphase is chunked at128 cloth faces
before exact contacts, retaining the original complete-sheet triangle IDs.

Use from the fitting/collection recipe:

```python
from contact_gate import check_frame, audit_binding

# Every actual current visible equipped collision surface, in world space.
surfaces = {name: (world_vertices, actual_triangles) for name in collider_names}
receipt = check_frame(positions, triangles, surfaces,
                      pins=[0,1,17,18,19,20,35,36], frame=240,
                      expected_surface_names=collider_names,
                      source_positions=old_source_positions,
                      source_pins=old_source_pins)
assert receipt['status'] == 'PASS', receipt

# Complete captured spine targets are verified before physics dispatch.
binding = audit_binding(initial_positions, pins, bone_local_pin_coordinates,
                        actual_spine_transforms, targets, actual_frame_ids)
input_receipt = check_frame(initial_positions, triangles, surfaces,
                            pins=pins, binding_declaration=binding)
assert input_receipt['status'] == 'PASS', input_receipt
```

Call `check_frame()` again on every actual native review phase with that phase's
actual body surfaces. Retain the per-frame receipts before summarizing them.
The check requires all2016 triangles covering all1008 grid cells, a nonempty
body inventory, nonempty finite indexed body meshes, and a nonempty pin set.
All body contacts reject, including clasp, neck, helmet and unpinned mantle.
The separately reported upper strip includes every triangle touching rows0..5
and therefore also includes the complete row5-to6 boundary. Sparse pins cannot
shrink this selection. There are no inferred covered-contact exemptions.

`audit_binding()` verifies recorded bone-local coordinates against complete
world spine transforms and targets, including the first target matching the
fitted initial pin coordinates. Its PASS proves submitted target arithmetic;
the source actor, rig, hidden old cloak and saved replay preservation must be
audited independently. The declaration records the new pin IDs and coordinates,
source hash, bone, phase IDs, transform/target hashes and actual target error.
It does not ask for human approval of ordinary new-garment fitting.

`test_contact_gate.py` reproduces the frozen R35 V6 rejection using immutable
captured native geometry. Its synthetic clear/boundary/binding examples are
narrow guard tests only. The actual R35 run and refusal cases are recorded in
`REGRESSION.json`.

Limits: inclusive two-sided segment/triangle tests do not certify coplanar
clearance or closed-volume containment. The base sheet's PASS does not include
Solidify thickness. Sampled-phase contact checks do not prove continuous motion
clearance, natural drape, a settled periodic loop, preservation or author
acceptance. Those are separate native and complete visual review requirements.

`audit_saved.py` is the bounded, read-only paired saved-scene audit for the
SHA-bound recovered R36 candidate. Give it a fresh external output folder as
its last script argument and run through `art/shared_gear/run_blender.ps1` with
`-TimeoutSec 600`. It preserves its progress before expensive stages, writes
original-state/motion and replay results before contacts, then checks actual
Solidify triangles at phases240/270/300/330/360 before the other integer phases.
The old state/motion collectors and exact single-addition guard are SHA-bound.
It opens the actual protected source for paired state; its241-phase motion
comparison uses the pinned R34 saved motion authority. It never saves or solves.
The compact supplemental capture hashes controls incrementally, avoiding the
old112MB expanded capture. Embedded material/world NodeTree animation bindings
are not separately captured by this compact version; the material animation
presence flags and complete original actor motion checks retain their stated
coverage. A stopped or incomplete run does not count as a pass.

`audit_focused.py` continues with saved original actor121 phases, raw/half
replay and actual shell contacts without repeating the broad state collectors.
`probe_subdivision.py` is a separate no-save Catmull Clark1 render probe; it
first checks five known comparison phases and stops if the actual shell is RED.
Current baseline/probe results and open checks are in `AUDIT_FINDINGS.md`.
