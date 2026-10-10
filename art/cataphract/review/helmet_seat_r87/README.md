# Seated helmet-as-head R87

Author: R86 helmet floats; make it smaller and lower, permit overlap. The existing helmet neck armor must make the join. See author_feedback.json and INCIDENT.md; R86 source/evidence preserved intact.

The original R81 helmet/plume are uniformly scaled to85% and translated75mm down/20mm back around pivot(-0.002,-0.38,2.24), identically on lamellar and complete original scale bodies. R86 was90%/25mm down: this is a further5.56% size reduction and roughly5cm lower. Original proportions and materials are preserved, including all194 plume shape keys and their values. No extra neck mesh. The original head is hidden but its geometry remains intact. Original bone attachment and body/pose/fists/horse/equipment/cape/materials are unchanged. R85's deformed crown recipe is not used.

seat_measurements.json measures original head-bone and body-collar surfaces in the rejected R86 fit. Whole-object or globally overlapping Z bounds are inadequate evidence of a collar join; central front samples and actual matched side views are used separately. build.py records source/saved signatures and explicit proportionality checks. Collar/head intersections are permitted by the current instruction, reported rather than silently suppressed.

render.py reopens source-pinned candidates and verifies unrelated geometry/materials/rig/object states, helmet/plume topology/UV/weights/material indices and hidden original head. Eight new native renders cover close front/side/rear and mounted context for each outfit. Four before references are copied **byte-for-byte from R86's actual after renders**, verified against its render receipt, at the same cameras, pose and lights. No coordinate restoration approximation, image generation or paint-over. Comparison sheets add labels and plain backgrounds only.

Headless Blender4.4, one owned job at a time from repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_seat_r87/build.py -Tag cat_r87_seated_helmet -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_seat_r87/verify_shape.py -Tag cat_r87_shape_regression -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_seat_r87/render.py -Tag cat_r87_seated_review -TimeoutSec 600
py -3 art/cataphract/review/helmet_seat_r87/compose.py
```

Status: PROPOSED static author review. No production action replacement, sprite export, game/runtime installation or desktop operation. Original full-motion cloth/plume source approvals are preserved separately; this static fit does not certify their new attachment or all appearance combinations. Full-motion fit/export and game acceptance remain open.
