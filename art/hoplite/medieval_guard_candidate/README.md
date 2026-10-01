# Medieval guard torso — first fitting

Author, 2026-10-01: "Scratch that" cancels the shoulder-strap addition. Try the
torso, shoulder armor, belt and skirt from `medieval-guard.zip`. **Appearance
verdict pending.** Existing Hoplite head and motion approvals remain in force.

Source archive: `C:/Users/danjo/Downloads/medieval-guard.zip`, SHA256
`8bb80c79e0149620e590d1c2d1335e4c53d2c169318fd4c966a5f766578aba01`.
The ZIP contains an embedded RAR, FBX and diffuse/normal/specular/gloss textures.
No creator or license file was included. Download page/creator/license requested
from the author; attribution unresolved. Local fitting preview only.

`source/guard_imported.blend` is the original import checkpoint of the single
unrigged `Char` mesh. The original FBX/textures are in `source/unpacked/`.
`donor_probe.json`, `selection.json` and `selection_proof/` prove selection:
68,312 faces / 68,425 vertices — vest/belt material 5, shoulder material 3 and
lower skirt component 1/material 1. Donor head, body skin, helmet, limbs, upper-arm
mail, hood, vambraces and boots are excluded. Source topology, UVs and material
indices are retained in the selected part; point/face attributes retain source IDs.

`build.py` opens the approved collar-removal assembly (`5a15b75`) and fits the
selected source to its existing rig. Original armor/tunic/buckle/slit liner are
hidden reversibly. New lamellae and straps use component-constant spine weights;
outer pauldrons follow upper arms/clavicles. The skirt is expanded around the
approved tunic rest envelope, with 14 mm clearance, and blends pelvis/thigh
weights so it lifts with a raised knee. An original-shirt copy, with the old skirt
excluded, is fitted beneath armor openings (XY .80; Z .97 about waist height) and
colored from the same trouser median as the approved sleeves. No original head,
limb, weapon, finger pose or motion file is edited.

`materials.py` reconnects the supplied textures to original UVs. Spec/gloss to
Principled shader mapping and .12 metallic on the leather/armor slots are proposed
render choices, not recovered source shader settings. The candidate packs textures.

`audit.py` reopens the saved file and checks archive-derived selection counts,
every face UV/material against the original import, normalized skin weights and
protected-object/pose fingerprints. It samples eight walk, eight run and one rest
pose. Intersections and cloth edge ratios are reported diagnostically: the latest
maximum ratio is 3.70 on the skirt, with contacts around overlapping layered
armor, helmet mail, beard and trousers. This is **not** a complete cloth-clearance
pass or a check of every action. Further motion fit/refinement is separate from
the author's first appearance verdict.

Review: `../review/medieval_guard_round1_2026-10-01/`. Four-angle static fit and
matched previous/new torso comparison use Cycles, actual atlas materials/light,
game team tint and approved metallic helmet. Diagnostic walk/run sheets use
four sampled poses from quarter/back views with the shield hidden. The equipped
16-phase run clip retains its approved 900 ms timing and lower spear carry.
No full sprite atlas, game installation or runtime variant change.

Rebuild using Blender 4.4 headless, two threads, BelowNormal priority:
open `../collar_removal_candidate/hoplite_no_throat_bib.blend` with `build.py`,
then open the candidate with `audit.py`. `run_preview.ps1` and
`run_motion_review.ps1` render the review inputs; `package_review.py` applies
the established team tint and verifies source/model SHA256s before packaging.
