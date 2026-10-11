# R89 material snapshot startup failure

The first builder failed before modifying any model or saving a native. It used
R88's node-only signature helper to inventory every original material, including
an unshaded material with no node tree. The original recipe and stderr/log are
preserved as `build_failed_unshaded_material.py` and `five_finishes_two_trims`.
No candidate native existed at failure; the protected R88 input remains intact.

The corrected builder uses the existing Cataphract complete-material signature
for the original inventory, as R88's builder does. It includes the unshaded
material rather than dropping it. The actual null-node failure is reproduced
before the corrected inventory is checked. New copied node materials continue
to use the packed-image-aware R88 shader signature. No geometry, tolerance,
material protection or palette scope is changed by this correction.

The second attempt caught a separate snapshot-adapter gap before saving:
Cataphract `common.state` inventories material slots for meshes only, while
Mameluke's existing metal trim also binds to curves. Trying to update an empty
curve slot array raised IndexError. The exact executed recipe is retained as
`build_failed_curve_slot_state.py`, with its logs. The corrected gate retains
the full object-state check and explicitly checks every actual mesh AND curve
material slot. It does not drop curves from the material scope.

Full new shader signatures and original materials are checked before save and
after reopen. Subsequent checks of all ten binding sets reuse these immutable
shader checks while comparing every actual binding, mesh, rig and object state;
changing bindings does not rewrite shaders. This avoids ten redundant full
packed-texture signature scans without changing protected data or tolerances.

The initial diagnostic renderer failed before writing any PNG: it guessed
`head` instead of the actual inspected `Head` bone. The failed recipe and log
are preserved. R88's source rig inventory confirms `Head` and `neck_01`;
the corrected renderer asserts that exact native landmark before using it.
This changes camera targeting only and does not edit either rig or the saved
material candidate. Close-ups are rendered first, followed by the ten finishes.
