# Cloak clasp seating, 2026-10-14

Author: “Oh I see, the claps for the clock are resting oddly on teh armor.”
Then: “Seems mostly fixed, but it's not resting flat”. Treat this as remaining
clasp seating feedback, not blanket approval of the complete forward source.

Baseline is shoulder F037d94bc, from ../shoulder_follow/candidate_receipt.json.
It retains the corrected27-vertex shoulder skin and the original gold brooch
placement. Preserve its scene, complete media, checks and private backup.
No game installation occurred. The previous skin fix did not establish that
the separate rigid gold clasp sat flush with the visible armor.

Investigate the actual visible gold brooch and armor contact. Fit only the
clasp's rigid placement/orientation so it rests flatter, without deforming the
disk, chest, hands, cloak or original action/physics. Check the whole source
action and multiple close angles. If its intended mounting surface moves
differently, measure that rather than hiding the problem with a single pose.
Keep original textures/UVs/materials, shoulder fix, fists/cuffs, weapons/shield,
horse and source motion unchanged. Author review and game acceptance pending.

Static seating A is retained under _work/preview_A. Its actual201-pose ray
diagnostic shows a new chest-only mount still lifts from the mixed spine02/03
armor during the bend (up to25.18mm sampled back clearance at frame40), and
has up to3.02mm sampled penetration in another phase. Do not promote that audition.
Keep preview_contact.json and its paired views as the failed constant-mount
reproduction. A local surface frame is needed, not another fixed chest angle.

Readback C0 had already failed its state comparison before the attempted stop.
The comparison incorrectly compared native tuple fields with JSON list fields.
Every actual differing field is recorded in state_readback.json; canonical
content hashes retain exact physical matrices, parents, bone, modifiers,
visibility, materials and action names while removing tuple/list representation
differences. C1 was also retained under _work/readback_C1_failed before this
comparison correction. Neither attempt rendered or promoted the candidate.

Code review separately caught that normal
normalization operated on a numpy view of the transform matrix. That would
erase the clasp's depth scale in the diagnostic's temporary matrix and cause a
false fidelity/contact measurement. No native candidate changed. Retain exact
recipe at _work/readback_C0_failed/check_render.py and logs ../_work/clasp_readback_C.*.
Use a copied normal vector and exercise the original/corrected diagnostic AST
before restarting. Keep all candidate geometry/contact/fidelity gates unchanged.
