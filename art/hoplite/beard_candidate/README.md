# Optional black beard

Author, 2026-09-30: "Can we try a black beard on the guy like the Norse beard?"
Also proposed occasional bearded Hoplites as appearance variety.

This isolated candidate uses Quaternius's CC0 `Hair_Beard`, the same source as
the Norse/Varangian option. It preserves native UVs, strand albedo and normal
detail, adding a near-black nonmetallic tint. All 596 vertices follow the actual
Hoplite Head bone. The lower locks receive a smooth forward fit, at most 25 mm,
to clear the neck mail; mouth roots remain fixed. No long hair is added.

Baseline: `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`,
SHA256 `7DA826F551E5E2859BBEDEC744CAA57F51461210426A79D30A64E22B63FD8C54`.
Permitted changes: add the separate beard mesh, its head weights, beard-only
lower-lock fitting and black material. Protect the existing skin, helmet/mail,
clothing, rig poses, fingers, weapons, shield and all motion source files.

`manifest.json` records source dependencies, recipe, geometry/pose fingerprints
and 32 sampled run phase/halfway poses. `audit.json` reopens the saved candidate,
checks the protected original objects and head attachment, and repeats the
beard/helmet and beard/gorget surface-intersection checks: zero pairs in both.
Face-root contact is intentional. Other animations and continuous clearance
are not covered by that sampled run audit. A numerical pass is not art approval.

Review: `art/hoplite/review/beard_round1_2026-09-30/`. Matched front/three-quarter/
side head views use atlas Cycles materials and lights; the shield is hidden only
in those face diagnostics. Eight-facing native stills keep the complete loadout.
The clean-shaven source and approved run remain unchanged. **Approved**, source/
package `c88dde5`: "That looks good, we'll have them randomly have a beard",
2026-09-30. Appearance and random variation are approved; frequency is unspecified.

Build with headless Blender 4.4, two threads, below-normal priority, opening the
baseline and running `build.py`. Reopen `hoplite_black_beard_r1.blend` and run
`audit.py`. Render with `review/tools/run_beard_review.ps1`. Review code can also
add this beard transiently with `HOPLITE_BEARD=black`; it is off by default.

## Approved variety; integration pending

Start with clean-shaven and black-bearded looks, using the existing independent
appearance-pool design. A one-card-each pool is a suggested initial equal mix,
not an author-approved percentage. Choose only after a successful recruit or
editor placement, save the selected look with the exact Hoplite global ID,
and retain it through actions, death and save/load. Preserve clean-shaven looks
for old saves without variant data. Explicit editor choices would bypass the pool.

The Hoplite route currently saves a set of exact IDs and selects a single art
set; it needs saved appearance metadata and both complete art sets. Recruitment
must consume a card only when the spawn succeeds. No runtime hooks or game files
changed in this appearance experiment. Final dual-variant atlases
and recruitment/save-load integration remain separate work.

Source: `art/varangian/head_variant_candidate/assets/Hair_Beard.gltf`, documented
in that folder's `source_manifest.json` and embedded CC0 license. Original donor
geometry is a human-authored reference; the earlier Varangian fitting is context,
not proof that this Hoplite fit is correct.
