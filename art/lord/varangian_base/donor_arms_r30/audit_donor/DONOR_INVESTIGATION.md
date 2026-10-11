# Lord arm donors: native source audit R30

This is a source/assembly investigation, not animation or complete garment acceptance.
The native protected Lord source is R29, SHA
`d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d`.
No source file is overwritten. Original source and equipped hand poses are retained.

## Distinguish the three actual donors

The Lord's current cuirass, belt, waist pad and skirt came from **Procedural chinese
armor test 4**, ghostnoface, CC BY 4.0. Original static donor:
`art/lord/model_edits/r14/_source/model/model.blend`, SHA
`d640ecba140d492365afaaa00985b3faf1bca12a83ba33558073bc15b0de9535`.
Its packed-texture version is `textured.blend`, SHA
`62f7d506d6c72c6635c4e156389cb41c7dc315c81706e99febba42d58709fc7b`.
Actual original geometry includes `Arm_low` (582 vertices, 1,052 faces),
`Shoulder3_low` (1,596 vertices, 2,136 faces), and `shirt_low` (470 vertices,
704 faces). These were not included in the current Lord's original chest-only
fitting. The donor has no rig/actions. Its `body_low` includes a static human
surface; its presence does not give an authored animation skeleton.

The Lord's current forearm splints and matching glove appearance came from
**Viking lamellar armor**, nordwar, CC BY 4.0. Original static donor:
`art/varangian/gear/_source/nordwar_armour/source/model/model.blend`, SHA
`d0dd09925356102ff527e5ad0afb3bada3a462eabe6f7211b39055267b40e4a5`.
It contains `Torso` (4,304 vertices, 6,897 faces), `Gauntlets_Boots` (6,746
vertices, 8,178 faces), and `Helmet` (1,417 vertices), no rig/actions.
Prepared `varangian_armour.blend`, SHA
`cd989efeaa02505c8d46a3909f7a2f85dfe4257814af3900a295b18d99b92c96`,
has body/arm sleeve deform groups and omits the original open glove fingers.
Current R26 source hands are the original closed Quaternius hands with glove
appearance; fitting a donor sleeve must not replace them with open rigid fingers.

The separately downloaded **Fantasy scaled armor**, nordwar, CC BY 4.0, is the
new full-arm covering source. Original DAE:
`art/fire_siphoner/_source/fantasy_scaled_armor/source/model/model/model.dae`, SHA
`06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f`.
It contains `Torso` (5,994 vertices, 8,187 faces), `boots` (5,686 vertices,
7,520 faces), `Helm` (1,935 vertices), no rig/actions. The source's front is +Y,
as verified by face opening/knee guards/chest clasp in the earlier source proof;
the Lord faces -Y. Rotate source geometry 180 degrees about Z before fitting.

All six native/DAE files remained hash-identical after read-only inventory.
Actual data are in external `inventory_v2/native_inventory.json`; the recipes
here reproduce the inventory without saving a scene.

## Actual full-arm component map

`source_proof.py` renders the actual original scale-armor components, not a
locally modified unit as a quality reference. Three source views were inspected.
Gold diagnostics identify shoulder plates, red upper-arm scales, blue continuous
forearm under-sleeves. `source_proof_v1/source_proof.json` freezes actual IDs.

| Lord side after the facing rotation | Shoulder plates | Upper scales | Forearm/continuous elbow sleeve |
| --- | --- | --- | --- |
| Left | Torso 9, 24, 30 | Torso 12 | Torso 7 |
| Right | Torso 10, 25, 31 | Torso 11 | Torso 8 |

These indices refer to connected components in the original
`art/fire_siphoner/carry_candidate/scaled_inventory.json`, not to face indices.
Extract using the recorded original vertex ID sets. Retain source UVs and PBR
maps. **Upper scale components 11/12 alone are not a complete arm.** The lower
sleeve components 7/8 overlap the elbow and reach the cuff; omitting them would
repeat the missing elbow/forearm problem.

At uniform source scale 90, Z offset +0.9 m, and 180-degree facing correction,
the left upper scales span X 0.1815–0.3621 m and Z 1.1779–1.4854 m; the left
forearm sleeve spans X 0.1809–0.4012 m and Z 0.9807–1.3063 m. Their elbow
overlap covers Z 1.1779–1.3063 m. Those are measured geometry bounds, **not
authored source joint locations**. The source is unrigged. Geometric shoulder,
elbow and wrist guides must be recorded as estimates and evaluated against
the current protected Lord joints, then reviewed from all sides through motion.

## Assembly boundary and verification

Preserve the exact R26 source rest rig, sealed controls, original closed fists,
neutral wrists, paired mace grip, uniform rig placement and current rigid
forearm bracers. Keep the full original arm hidden as an unmodified guard
authority. Derive a hand-only display subset with original coordinates, UVs,
materials and deform weights. Hide only the obsolete giant sleeve/cap display.

Fit original donor shoulder/upper/lower-arm geometry to the protected source
arm rest frames. New deform groups are limited to that side's upperarm and
lowerarm; do not transfer arbitrary nearest-body/waist weights. Shoulder plates
must remain rigid; cloth must bridge the elbow, retain an overlapping cuff,
and move on the same original guarded arm chain. Original donor open hands are
not imported into the displayed grip. No existing body/action/material/waist or
skirt mutation is authorized in this arm-only prototype.

The current build recipe records its approximate original A-pose fitting guides,
new part selections, original texture hashes and scope. The fresh native audit
checks protected source deltas, original hand subset UV/coordinates/weights,
same-side normalized skin, unchanged evaluated face counts and finite surfaces
across 121 carry-walk poses. Surface overlap counts are diagnostics; source
finger/pose preservation does not establish new sleeve fit or complete clearance.
Native front, side, rear and close-up images must be inspected before the parent
integrates the candidate. Full combined motion/cloth/author review remains separate.

Existing provenance remains in `CREDITS.md`. Source pages:
[scale armor](https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276),
[Viking lamellar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[Chinese armor](https://sketchfab.com/3d-models/procedural-chinese-armor-test-4-e8a284dadb6a4aa09491b5735a9b0a7d).
Licenses/attribution are inherited recorded evidence, not a new acquisition or
redistribution authorization. Raw model sources remain private/ignored.
