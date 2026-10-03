# Cataphract: original Varangian lamellar pattern on the horse

The horse's body, neck and face armor now use the original Varangian plate
albedo, metalness, roughness and normal details. Rider equipment and the horse
armor shape remain unchanged. This is a separate static review candidate.

- [Horse armor before/after](horse_lamellar_before_after_r4.jpg)
- [Complete unit: three-quarter, side and rear](cataphract_varangian_horse_angles_r4.jpg)
- [Original source patch and sprite-scale inspection](lamellar_source_and_native_r4.jpg)
- [Source attribution, calibration and reproduction](../../candidates/varangian_barding_r4/README.md)

The pattern scale is measured from the original source plates (about 26.6 mm
wide and 67.0 mm row height). Three section-specific shader mappings reuse the
original horse armor UVs. The shader retains the Varangian's steel shading and
wear; the normal map supplies the original surface relief.

`saved_checks.json` records 50 protected mesh geometries, original UVs and
weights, unchanged rigs/attachments/modifier states, and zero world-coordinate
drift in every visible mesh. `evaluation_probe.json` documents the rejected
new-UV trial; that construction is excluded from this candidate.

**Coverage:** one static mounted rest and texture preservation. Animations,
gold variants and cloak contacts have not received additional validation.
Author review is pending. No sprite atlas or game deployment was performed.
