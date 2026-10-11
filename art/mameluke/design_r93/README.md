# R93 — Mameluke scale head and neck review

This replaces the author-rejected **R92 static review**, not the animation bank
or an installed unit. R92's native, commit `9b514ce2`, and Downloads ZIP remain
unchanged. Author acceptance is pending.

## What failed, and what changed

The back-head opening was real missing rendered geometry: a stale R26 Mask
removed 158 original scalp vertices. Hair was not the cause. The Mask is now
disabled in the production native and the complete original skull is restored.

R92 also extended 170 neck vertices by up to 65.86 mm while leaving the native
neck inclined forward. R93 restores the original human source, recovers 81
actual source neck vertices/140 faces, makes the native neck/head upright, and
seats that coupled assembly 15 mm lower. Native rest lengths and pose scale
components remain exact; face and skull coordinates are not sculpted or moved
as detached objects.

The recovered source neck included a broad upper-chest flare: its cut was about
286 × 183 mm, versus the armor's 115 × 86 mm opening. Copying it unchanged made
a skin bib and side tongue. Only the labeled lower-neck transition is fitted
to the actual armor opening. This is substantial fitting, **not** a tiny neck
translation: the largest world displacement is 123.2 mm at the source flare.
295 original vertices are permitted to change; 1,308 original head vertices
outside that explicit selection remain exact. Armor mesh coordinates remain
exact. Only its native neck-weighted collar region follows the corrected joint.

All 34 logical skin-cut nodes (38 raw UV-seam copies) sit 4 mm inside and 7 mm
under the actual 14-node collar lip. An independent dense check samples every
cut edge and all eight sectors. A separate static triangle audit detects no
new degeneracy, flipped comparison normals or strict nonadjacent crossing in
the 666 affected triangles; it records the substantial compression explicitly.

The helmet and folded wrap receive one proportional 1.075 fit and 9 mm rearward
seat. Original folds, mail rings, UVs and materials remain. Checking all 1,401
helmet components finds zero head/eye crossings, including nasal guard and
wrap checks. The 740 old lower-mail crossings disappear through proper neck
fitting; no rings were inflated or removed.

The neck correction exposed a hard nape shading seam. A narrow normal patch
failed, and an initial albedo diagnostic mistakenly edited an unused DATA
material while the mesh used an OBJECT-linked material. Both failures are
preserved. Correct actual-material tests identified a normal-fan discontinuity.
The final neck/nape correction changes 2,716 corners and protects the absolute
decoded directions of 6,392 face/scalp corners exactly. Stored packed normals
alone were not a valid shading guarantee. No shader or texture was changed.

## Reproduction and review

Use this private repository plus the frozen R92 native at the exact path/hash
in `../design_r92/scene_receipt.json`. The source glTF/binary hashes and recovered
vertex correspondence are in `pose_audit/original_neck_payload.json`. The
Downloads package is a native review backup; it does not replace those inputs.

Run headless Blender 4.4 through the existing hidden runner:

```powershell
./art/mameluke/design_r93/run.ps1 -Stage build -Tag UNIQUE_BUILD_TAG
./art/mameluke/design_r93/run.ps1 -Stage render -Tag UNIQUE_RENDER_TAG
./art/mameluke/design_r93/run.ps1 -Stage render_full_helmet -Tag UNIQUE_HELMET_TAG
```

Outputs are outside Git under `%LOCALAPPDATA%/CodexArt/shcde-mameluke-design/design_r93`.
The recipe refuses to overwrite prior native/media evidence. Use a fresh output
name/directory for another revision, rather than stacking edits on this model.
The helpers must remain frozen while a build runs. `build.py` saves and reopens
the native, checks all three rigs/rest data, 24 original actions, 269 material
graphs, 97 packed images, 122 other meshes and attachment state, then verifies
all ten finish/trim registries. Head topology, UVs, weights and final packed
normals are also checked after reopening.

`render.py` renders five uncovered and five dressed head angles, plus two whole
mounted views, directly from the saved native. Its first dressed views cropped
the tall helmet and are superseded. `render_full_helmet.py` derives replacement
camera framing from the actual evaluated head and kit, updates the dependency
graph before measuring, and asserts padding in every projection. The canonical
`render_receipt.json` selects only these complete dressed views. Preview
visibility isolation is never saved into the model.
Opening an image does not constitute approval: each actual complaint must
receive an explicit visual verdict. The independent reports are in
`review_audit/`.

The complete frozen neck-helper dependency list is
`pose_audit/collar_audit/review_manifest.json`; it includes the actual normal
diagnosis receipt consumed by the normal helper. `review_receipt.json` verifies
every listed file against its recorded hash. `package_receipt.json` records the
Downloads backup and verification of every archived member. These supplemental
review records do not modify the saved native or retroactively certify motion.

Start future fitting work with [the executable-check checklist](head_audit/STATIC_FIT_CHECKLIST.md).
The labeled lower-neck selection, actual collar boundary, source correspondence
and proven anatomical axes are reusable inputs. Do not substitute a broad
height test, one nearest point, an opaque-shell-only test, a raw data hash or
preserved encoded normals for the actual evaluated surface.

## Remaining gates

Author native review, motion-carrier adaptation, all-action garment clearance,
full finish/horse/loadout/team gallery, mounted-bow bank audit, sprite export and
game integration remain open. The original Mameluke rig/actions are preserved;
they are **not** connected or revalidated on this separate static carrier.
No game, Steam or desktop control was used and nothing was deployed.

Inherited asset licenses remain in force. The complete scale suit is
Nordwar's *Fantasy scaled armor* (CC BY 4.0), used from the already fitted
Cataphract source. Source:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
The body/head source is the existing Quaternius CC0 model. This is a private
review package, not a standalone public redistribution bundle.
