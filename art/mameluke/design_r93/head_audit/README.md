# R93 independent rear-head visibility audit

This is a read-only diagnosis of the rejected R92 static native scene. All six
renders were individually opened and inspected. No native candidate, baseline,
shared documentation, sprite or game file was changed.

Source: `design_r92/scene_receipt.json`, saved scene
`C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r92/Mameluke_R92_Original_Cataphract_Assembly_Neck_Fit.blend`,
SHA256 `a056282e50be3ad9a3615f9910bc72efe950c84ee612de72bab2d6728b99f3a0`.

## Reproduced cause

The rear cranium is visibly hollow in the naked mask-on proof. This is not an
absence of hair. `CC0_Head_Only` has an active `Hide_scalp_covered_by_helmet_R26`
Mask after Armature, using `Keep_exposed_face_ears_neck_R26`. Disabling only that
Mask in memory restores 158 face-bearing original vertices and 344 polygons;
the continuous-looking original back of the skull returns in the naked proof.
Head raw topology/coordinates/materials/UVs/weights are unchanged in this test.

Native counts at frame 1:

| State | All evaluated vertices | Face-bearing vertices | Polygons |
| --- | ---: | ---: | ---: |
| Mask active | 1445 | 1424 | 2552 |
| Original scalp restored | 1603 | 1582 | 2896 |

Restored surface world bounds, metres:
`(-0.077561, -0.329707, 2.168084)` to
`(0.065482, -0.245898, 2.294933)`.
These are actual face-bearing original points, not loose legacy vertices.
Raw topology contains seam boundaries even without the Mask; these counts do
not assert the entire source head is watertight.

The equipped restored-skin proofs show scalp protruding through the rear metal
rim. This independently reproduces the fitting defect the old Mask concealed.
Simply switching the Mask off therefore diagnoses the opening but is not a
finished helmet fit.

## Provenance of the defect

`design_r26/build.py:30` creates this Mask after a 10% helmet shrink. Its
selection is only Head-local rear Y > 20 mm, Z > 60 mm and |X| < 115 mm; there is
no shell-occlusion requirement. `design_r26/README.md` explicitly records that
rear scalp poked through the shrunken shell and was hidden as a visibility
solution, not proof of whole-shell clearance. This stale visibility choice
survived the R92 body/armature remount and leaves real skull surface missing.

## Narrow correction recommendation

1. Restore the original rear skull surface. Do not add hair or a tube to conceal
   an intentionally hidden anatomical surface.
2. Establish the correct complete head/neck posture first. The R92 naked rear
   proof also makes the flared, stretched lower neck obvious; this audit does
   not solve that pose or accept R92's 170-vertex lower-neck extension.
3. Fit the helmet's actual shell around the complete skull in that posture,
   keeping nasal/eye clearance and original recognizable proportions. The
   current mask-off rim penetrations require this separate correction.
4. If retaining any scalp Mask, select only surface demonstrably hidden inside
   opaque helmet geometry. Chain rings and a historical coordinate predicate
   do not guarantee coverage. Inspect equipped back, both true sides and rear
   quarters with no hair needed to conceal a hole.

Keep the full original skull and its current bind/source available in semantic
anatomy records. Mask membership needs its own coverage regression after head
pose, helmet shape/seat, attachment or carrier changes. Geometry preservation
alone cannot certify visible anatomical coverage.

## Evidence and reproduction

Actual image directory:
`C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/head_audit`.
Compare `naked_masked.png` / `naked_restored_scalp.png` for the missing surface,
then `masked_back.png` / `restored_scalp_back.png` and the matching `*_right.png`
for the unsolved shell fit. Native Cycles 8 samples, CPU one thread, production
`hoplite-b` lighting. `audit_receipt.json` records original point IDs, original
and evaluated counts, modifiers, source and render hashes. Unique log retained:
`logs/rear_scalp_mask_audit_v1.log` and `.err`.

The current script freezes its output; a repeated diagnosis needs a new scoped
output/version rather than overwriting evidence. Run the supplied `run.ps1`
only on a fresh uniquely named audition. Scope is the R92 static frame 1; no
motion, final head fit, current art acceptance or installation is certified.

## Whole helmet fit follow-up, 2026-10-11

The skull Mask is one defect. It does not explain or correct the independently
rejected neck cut, posture, lower neck/collar fit, or mail drape. No complete
assembly has been accepted by this audit.

Actual asymmetric face/nose, rear and side regional proofs were rendered and
opened (`regions_front.png`, `regions_back.png`, `regions_side.png`). They
confirm anatomical head +Z is up and -Y is front. Quaternius native Head bone
+Y is up; using bone XYZ directly as anatomy is wrong. The v1 nonempty-region
guard rejected that misuse before any fitting result, and its script/log remain
frozen. The verified construction is columns native X, minus native Z, native Y
normalized, with the native Head origin retained.

The original opaque shell connected component has 6177 vertices. Restoring the
whole skull exposes 246 shell/head crossing pairs, 214 involving the restored
scalp, and a worst rear radial deficit of 11.177 mm. Coarse and fine auditions
are in `helmet_fit_probe.json` and `helmet_fit_fine.json`. The small proportional
candidate is a 1.075 scale around anatomical `(0, 0, .14)` plus 9 mm rearward
translation. This is 96.75% of the pre-R26 shell size. In the frozen R92 head
frame it clears shell/head and eyes; nearest sampled skin/shell distances are
rear 1.364 mm, forehead 1.815 mm and crown 8.843 mm. Radial misses at face/ear
openings are recorded and are not passed as coverage.

The first radial cloth reseat refused 102 ray misses. 101 already occur in the
original R92 shell and 32 in the fitted shell; the bottom/front brow/nasal seam
has no wall at those ray heights. This failure is frozen in
`failed_helmet_fit_wrap_rays_v1.py`, `ray_debug_receipt.json` and unique logs.
Do not skip points or silently invent a nearest-wall replacement.

The explicitly selected alternative uniformly transforms the entire existing
helmet (138451 vertices, including all nasal and mail geometry) and all 52992
folded-wrap vertices together. It preserves all relative forms, connectivity,
UVs, materials and weights; cloth height changes from 90 to 96.75 mm and cloth
fullness scales by the same 7.5%. `helmet_fit.py: pure_uniform_kit` implements
this without opening/saving scenes. `fit_helper_test.json` verifies stored
coordinate round trips and 123 other meshes unchanged. All three actual native
`fit1075_*` proofs were opened. The head/neck remains rejected R92 anatomy in
those helper-only proofs; they are not a finished model.

The separate actual R13 nasal set has 4707 vertices/4640 faces. Both the nasal
region and folded wrap have zero head/eye crossings in the helper audition.
The opaque shell has zero crossings. The complete helmet still has lower mail
contacts: 588 pairs on 41 separate 60-vertex rings in the rejected R92 neck.
These must not be merged into the shell's zero-contact result.

Root's later case restores original skull/neck, appends the actual authored
neck faces at source floor 1.49, and uprights the native neck/head with a 15 mm
seat. This audit reproduced that case numerically without rendering another
copy or saving a scene. `current_kit_numeric.json` confirms actual evaluated
helmet vertices equal the raw rigid geometry exactly; shell, nasal, eyes and
wrap checks remain zero. All 740 remaining head/helmet pairs are on 52 separate
60-vertex mail rings, below the Head origin at Z -30.48 to -93.68 mm. They affect
31 original lower-neck and 13 appended-neck vertices and no restored-scalp
vertices. The worst ring's local skin-normal projected depth is 8.577 mm,
median 3.907 mm: this cannot be dismissed as negligible wire overlap. Signed
nearest-face projection is a local diagnostic, not proof of global containment.

`contact_components_corrected_receipt.json` contains exact original ring/skin
IDs, face IDs, bounds and depth readings. These findings were shared with the
neck owner. Root's visual neck-only review still rejects a skin projection and
collar gap. Fit the actual neck base/collar relationship first, then rerun the
mail audit. Do not inflate mail to conceal defective skin geometry or claim the
complete kit is clear because only its opaque shell passes.

The helper's `shell_head_audit` and `kit_clearance_audit` refuse an active stale
scalp Mask. They distinguish opaque shell, actual full helmet, actual nasal,
folded wrap and eyes; the full audit also verifies the actual evaluated helmet
geometry before using its original region IDs. These are static fitting checks,
not a completed animation or an author acceptance.

## Fitted-neck regression result

After the collar owner and parent inspected the four uncovered fitted-neck
views, the independent numerical check reproduced the frozen helper SHA
`1519429a37719df989bc548c6b89a284edc3408b7c021c3460c55a9cd26b4f80`.
`contact_components_fitted_receipt.json` records the source, selection and actual
opening dependencies, source restoration, authored append, native posture and
the explicit lower-neck fit. Both this case and the previously failing 740-pair
case use the exact same 1.075/+9 mm proportional helmet/wrap transform.

The complete evaluated helmet's 138451 vertices, 138236 faces and 1401 connected
components now produce **zero head and eye surface crossings**. Actual nasal
and folded-wrap checks are also zero; nearest nasal/face-region distance is
1.815 mm. No additional ring edits, mail inflation or anatomical Mask was used.
This isolates the erroneous lower-neck/garment fit as the cause of the residual
mail crossings in this static case. The owner separately reviews neck shading
and the actual saved complete assembly. This receipt is not a whole-motion,
author acceptance or installation claim.

See [reusable static fitting checklist](STATIC_FIT_CHECKLIST.md) for the required
source-region, whole-kit, complete-boundary, decoded-normal and native-review
gates derived from these failures.
