# Cataphract: open saddle area between front and hind armor

The middle body armor is removed around the saddle and its blanket, leaving
separate front and hind protection. Head/neck armor, tail split and the original
Varangian lamellar textures remain. The full original body shell is preserved
as a hidden checkpoint.

- [Matched side and overhead before/after](horse_saddle_gap_before_after_r5.jpg)
- [Front, rear and complete mounted views](cataphract_front_hind_armor_r5.jpg)
- [Recipe, exact sources and check coverage](../../candidates/saddle_gap_r5/README.md)

The actual body-shell opening is **698.2 mm**, enclosing the existing saddle
blanket's longitudinal extent. All 50 original mesh geometries and UVs/weights
are preserved. Unrelated visible geometry has zero coordinate drift. Static
triangle-pair counts are zero against the horse, saddle, rider's armor/hands and
existing cloak. Detailed results: `saved_checks.json`.

**Coverage:** one saved mounted rest. Existing animation binding is retained,
but gait/combat/death behavior and a new cloak bake are unvalidated. The old
complete-shell collision proxy must be updated before rebaking the cloak.
Author review is pending; no sprites or game deployment in this pass.
