# Original Nordwar skirt inspection — 2026-10-02

The author correctly questioned the claim that the original Viking lamellar
outfit had only padding below the cuirass. Inspection of the untouched downloaded
mesh shows lamellar continuing **below the belt**, over the **upper part of the
padded skirt**. Padding continues farther down beneath the metal. The original
also includes separate splinted shin guards and boots.

The complete 4,304-vertex / 6,897-face source torso is retained in the fitted
Varangian donor and the Cataphract's `Cataphract_Varangian_Torso_R1` (see the R1
fitting recipe and recorded counts). The Cataphract torso importer does not trim
or delete its skirt faces. Its mounted posture makes this short lower metal
section harder to distinguish from the belt and saddle.

`inspect_original.py` opens the untouched downloaded source, uses its original
full-resolution albedo, metalness, roughness and normal maps, and renders front,
side and rear views. Presentation transforms are temporary. Neither the original
download nor the Cataphract candidate is saved or edited. The source hash and
view paths are recorded in `receipt.json`.

Repeatable lesson: a texture atlas is not enough to establish where an armor
component ends. Inspect the original geometry in multiple views, locate the
belt and garment hems, and distinguish the absence of a separate mesh from the
absence of a visible armor section. Do not infer a missing section from a mounted
render alone.

Source: nordwar, *Viking lamellar armor*, CC BY 4.0; existing attribution is in
`CREDITS.md`. This is a static source inspection, not animation validation or a
game deployment.
