# Inspection arm gold R40

The author finds the scale mail on the arms washed out compared with the chest
armor and helmet. Preserve the current model and two-handed mace hold. The cape
is owned separately; this branch changes only the arm-scale material after the
actual node/UV/map inventory and a matched lighting comparison justify it.

Source: the completed slow inspection actor, SHA
`38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef`.
Protected: all mesh coordinates/topology/UVs/weights, rig/rest/constraints/actions,
original fists and paired carry, all unrelated materials and original images.

Offline construction history identifies six `Lord_R30_Scale_*` arm meshes using
`Lord_R30_NordWar_Scale_Original_PBR_Gold`. The donor recipe retains its four PBR
maps; an albedo multiply `(2.8, 1.7, 0.47)` is blended with original albedo through
the original metallic map. Chest `Lord_R39_Armor_00` has the later R38/R39 patina,
crease shading, roughness and relief treatment; the helmet uses the R37 hammered
finish. These different constructions are evidence of different shader paths,
not yet proof of the visible cause. EEVEE motion-preview highlights differ from
the production Cycles appearance, so lighting and material contributions must
remain separately identified.

Next: run the read-only `inventory_materials.py` under the parent's exclusive
native slot. It records exact current nodes, links, image hashes/color spaces,
material-face counts and UV centers, and checks the unchanged compact model
signature, native arm/fist and clavicle guards. No save, render or solve occurs.
Then use the current maps and metal mask for the smallest reversible shader
correction. Do not assign the chest material wholesale or flatten the arms to a
solid gold color. A material copy/slot-only patch must be verified against the
source at the same pose/camera/lights; normal/roughness/detail and nonmetal parts
remain protected. Author review, cloak interaction and deployment stay open.
