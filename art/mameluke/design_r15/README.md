# Mameluke R15 — gold armor trim

Author: "Excellent, the armor looks good too. Let's make the leather on the
armor into gold trim." R14's lower helmet/deeper skin is accepted for the static
appearance. Source is its frozen scene/hash, recorded in the manifest.

Convert the leather bindings around the rider's chest/shoulder plates and the
bands bordering arm/leg plate armor to aged gold. Preserve dark plate fields,
padded cloth, pants, boots' leather bodies, sash, skin, helmet, nasal bend,
weapon, horse coat, saddle, bridle and reins. Match the separate horse-armor
hem/seam edging to this new trim. This is a material change, not new geometry.

`probe.py` inventories exact source slots and exports their existing packed
base/metallic maps unchanged for identification. The active torso uses
`Varangian_Gold_Trim_Albedo`; the alternate padded-team slot has zero faces.
Do not mistake that unused slot for the visible padded sleeves. Those sleeves
are separate UV islands within the active imported texture.

`trim_shader.py` builds a 3D material selection from original UV fields,
warm brown albedo, low source metallic value and neighboring actual plate
metal. Source-map samples at 0.012 UV cardinal / 0.009 diagonal offsets select
bindings near plates (about 12 texels on these 1024-pixel atlases). The cloth
islands are excluded by field bounds and plate proximity. Original maps are
not painted or regenerated. `selection_review.py` produces actual front and
quarter red-selection proofs, inspected before saving the edited scene.

Selected areas receive warm worn gold, metallic .95 and roughness .32, with
source luminance variation and original normal detail. Dark-plate material
branches remain outside that mask. The five separate horse hem/seam objects
using `Cataphract_R10_Rider_Matching_Hem_Leather` receive a copied gold material
(.95 metallic/.35 roughness). Their existing detail remains; saddle/harness
materials are not reassigned. The manifest lists all seven changed objects.

Check all geometry/UVs/weights, world transforms, both rigs and unrelated
material bindings before and after saving/reopening. Check copied rider
material normal links against the source. Actual matched front and mounted
before/after, plus quarter/rear/side views, use Cycles and sprite lighting.
This validates static appearance preservation, not action or game behavior.

`render_review.py` reopens the hash-verified candidate and appends any unused
baseline materials Blender discarded when saving. Those materials are used
only for the before comparisons; review rendering never saves over the model.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r15/probe.py -Tag mameluke_r15_trim_atlases
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r15/selection_review.py -Tag mameluke_r15_gold_trim_selection
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r15/build_review.py -Tag mameluke_r15_gold_trim
python art/mameluke/design_r15/compose.py
python art/mameluke/design_r15/backup.py
```

Scene/recipes/reviews are retained in the CRC-verified Downloads zip. To avoid
duplicating the baseline on a nearly full drive, the source is retained in the
existing verified `Mameluke_Lower_Helmet_Deeper_Skin_R14_2026-10-04.zip`.
The R15 archive includes its baseline archive/hash reference.
New trim awaits author review. No animation, sprites or game deployment.
