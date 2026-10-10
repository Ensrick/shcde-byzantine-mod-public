# Static outfit cloth recovery: local findings

This is a self-audit of R90, not an independent review or a universal cloth recipe.

1. Mesh/material preservation can preserve a bad displayed action frame. Inventory active shape keys, frame, action assignments and evaluated extent before inheriting a CURRENT outfit scene. Here an R68 death opening was inherited before the scale outfit.
2. Keep the tailoring pattern separate from the folded initial drape. Recovering an earlier displayed garment alone does not recover the solver's flat rest-key dependency.
3. Layered body/armor meshes need an exterior contact representation that excludes internal layers. The current rider back and mount top are sampled from evaluated current surfaces, with actual Blender Collision enabled and recorded.
4. Inventory every visible obstacle in the garment footprint, including tail closures and saddle rims. A selected six-object contact check missed both; the all-visible native audit found them. Check the final Solidify/Subsurf output as well as raw solver samples.
5. Steep saddle geometry made the projected sheet unstable in this local test. Preserve that failure; test the actual single rigid rim separately rather than altering protected armor or pushing out a native cloth result.
6. Record sewn contact exclusions explicitly. Shoulder-fold surface pairs remain a disclosed limitation requiring visual review; they are not a collision-free result.
7. A successful static settle does not certify any animation. Keep native setup/raw samples and the exact source hashes, preserve production action approvals, and fit/review complete actions separately before export.

Evidence: INCIDENT.md, source_probe.json, restore_source.json, scene_receipt.json, contact_locations.json, saved_checks.json, native multi-angle views and self_review.json. Original/failed local scenes remain under _work with unique trial names.
