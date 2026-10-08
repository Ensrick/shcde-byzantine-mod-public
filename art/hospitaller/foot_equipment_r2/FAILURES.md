# R2 Failures And Repeatable Lessons

Original author rejection and acceptance matrix:
../sword_options_r1/SHIELD_REJECTION.md. Failed R1 commit/source/media preserved.

1. A import failed before a candidate save: Blender's library context rewrites
   its assigned list in place. Giving it the same `names` list changed strings
   into Objects. Use a copied list. Private log/folder retained.
2. B is rejected: linked library objects' matrix_world was sampled before the
   dependency graph updated. Normalized source transforms read as identity;
   the sword became enormous/offscreen. All four failed stills were opened.
   Source/audit/render/logs retained. Added actual post-link graph update and a
   one-unit source-world-extent assertion, plus candidate physical grip-size and
   in-hand anchor checks. No-sword/body-crossings alone cannot detect missing gear.
3. The original audit's raw quaternion dot test assumed unit coefficients.
   Quaternion rotations must be normalized for angular comparison, while a
   separate raw coefficient comparison guards original source preservation.
4. C is rejected by the raw coefficient guard: `make_compatible` changed
   non-forearm quaternion coefficients (maximum0.196807), though normalized
   rotations/body endpoints agreed. D uses sign-only `negate` on a negative
   dot product. Reopened D raw source coefficient error is exactly zero.
   C source/audit/media and all logs retained; no failed candidate promoted.
5. Initial D sheet truncated the last label by a few pixels. Larger footer
   margin was added; differing published files are never overwritten. The
   `_Review.png` page was reopened and all labels fit. Earlier sheet retained.

Existing source logs warn about an inherited Standing R6 wind/rigid-body relation.
That unrelated source data is retained; no live solver runs on final displayed
garments. These warnings are not a new cloth bake or evidence of stable contacts.

The gate is scoped: baseline RED10 actual torso pairs vs D zero over16 phases,
151 half-frame source/grip/socket samples, saved mesh/rest/action preservation.
It does not certify every skin/strap contact, uncalibrated anatomy, source cloth
or final motion. Source contact selection cannot be empty to pass. Single-agent
second-pass inspection is self-review, not independent acceptance.
