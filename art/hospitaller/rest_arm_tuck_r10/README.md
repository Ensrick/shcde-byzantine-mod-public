# Right Arm Rest Tuck R10

Request: "Keep the right arm tucked in a bit more."

## Scope

Start from the exact R9 clothed four-shield rest, SHA256
`135071a46c500bf2b5a948c5ff523604f9f12322bd0b8e413cc4734f1e32f3a9`.
The candidate is a static rest-pose proposal, not a new animation bank or
approval of all previous garment/equipment work.

Rotate the native right upper arm inward by a small bounded amount. The connected
forearm and original fist follow it; all four sword parts retain the same rigid
hand-relative mount. A 0.01-degree hand down bias avoids the strict blade-direction
check's floating-point boundary. No elbow inversion, grip reversal, finger edit,
limb stretch, gear resizing, left-chain change or garment inflation is allowed.
The existing native constraints and IK ranges are preserved, not widened.

## Evidence

Final candidate E SHA256:
`216ebbbc0e2fd75e4328ce02d84280b28004f4f810f7c430e4acb915494b196c`.
The 10-degree upper-arm turn reduces the elbow's lateral shoulder offset from
0.394992 to0.320260 review units (18.9%). The wrist moves fromX-1.33358 to-1.17200
while the shoulder remains fixed. Reopened measurements retain10-degree positive
elbow flexion, zero socket gap, 29.005-degree wrist bend and near-zero wrist roll.
All126 mesh/weight/UV sets,41 materials,82 packed-image identities,78 rest bones
and105 earlier action sets match; there are no unpacked-image coverage limitations.

`manifest.json` binds the actual source/candidate scenes, measurements and
Downloads images. `build.py` reopens the saved candidate and checks five static
phases, including fractional frames. At each phase all four shield boards are
checked against body, helmet, mantle and cape. The original body-weight/UV data,
material/packed-image identities, rest skeleton and old action curves are hashed
before editing and compared after reopening.
Unrelated mesh transforms are compared against the same source phase. The three
existing bone-parented right-arm collision hulls must follow their original
bone-relative mounts; their expected movement is not frozen or counted as drift.

Arm/mantle and forearm/torso checks require nonempty vertex-weight selections.
Sword metal must clear the body; the wooden grip's expected glove contact is not
misreported as a failure. Every sword part must clear helmet and garments. Actual
evaluated triangle intersections are checked, not bounding boxes. The original
two wrist-roll negative tests must reject and exactly restore the pose.

`render.py` uses the existing native atlas lights, fixed orthographic cameras and
paired native-team masks. Preview sheets include five clothed angles, three
unobstructed arm diagnostics and matched R9 before/after views. Garments and shield
are hidden only in unsaved diagnostic render state, never removed from the model.
`compose.py` checks nonblank pixels, framing and identical mask alpha before
publishing new, hash-verified Downloads files. `record.py` refuses incomplete,
stale or colliding receipts; `test_record.py` exercises the real receipt and
negative cases.

## Limits

This is a static rest fit only. Inherited back-cloak/body contacts, layer seam,
alternate strap comfort, full sword-and-shield animations, rights, sprite export
and in-game acceptance remain open. No runtime, sprite, install, game launch,
desktop or preview-server changes were made. The new pose remains subject to
the author's visual review. The source and unsuccessful tooling trials remain
unchanged in scratch.

Reviewer: Sol, single-agent visual/self-audit,2026-10-09. All four published
Downloads sheets were opened: five clothed angles, three unobstructed arm angles
and the matched source/candidate proof. The tuck is visible without moving the
shoulder socket or creating a new checked mantle/body/gear intersection. Ten
receipt tests pass. This is not independent review or the author's verdict.

Preservation coverage does not assert arbitrary mesh attributes/corner normals,
simulation caches, custom properties or external non-image resources. Modifier
graphs are not edited; native constraints/IK settings and saved evaluated contacts
are checked separately. Unpacked image limitations, if any, are recorded rather
than treated as verified pixels.
