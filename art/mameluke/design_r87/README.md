# R87: entire Nordwar scale outfit, original head/neck retained

Author correction: the entire completed Nordwar set, minus its helmet. Restore
the armor below the waist, and retain the rider's neck. This supersedes R86c's
partial outfit. R86c's exact source, native, media, logs and Downloads ZIP remain
unchanged at commit `1af4f1b5`. There was no installation.

## Actual source and correction

Fantasy scaled armor, by **nordwar**, **CC BY 4.0**:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276

The original donor is the hash-pinned `H9_prepared.blend` in `intake.json`.
Both authored meshes, **Torso** and **boots**, supply the completed outfit.
The donor **Helm is excluded**. Preserve its original UVs and worn PBR maps;
the representative review uses the source steel finish. Other finish/trim/team
and action assemblies remain later work.

R86's source-facing identification was wrong: the helmet nasal/face opening
(source component33) and the boot toes face **+Y**, whereas the rider faces
**-Y**. R87 rotates the full source 180 degrees before fitting and recomputes
the source components' anatomical bounds. The original helmet proof is
`../asset_review_r2/H9_A.png`, whose recorded camera is on +Y. R86's shin scale
panels and boot toes faced backwards; static preservation checks missed that.

The earlier recipe also masked out the belt, crossed straps and medallion.
R87 retains all 5,994 donor Torso vertices, including these components, the
lower coat panels and trousers. Forearm armor, shin scale plates, boots and
their straps come from the full boots mesh. Only the donor's incompatible
open-hand fingertips remain excluded to preserve the actual current power
grips; original hands and finger poses are not changed.

The current native is **R87b**, identified by `scene_receipt.json`. Its neck
continuation comes from 31 actual lower boundary points of `CC0_Head_Only`,
with the unchanged head skin material and source deform weights. Three contour
rings make 62 faces below the original neck. Original head, body, hands and
joints are unchanged. Inspect `Mameluke_R87b_Actual_Head_Neck_Continuation`.
Its fit still requires the author's visual verdict.

The first R87 neckline was selected from the tunic body and proved to be a
rectangular clothing collar colored as skin. It is **rejected**, hidden in
R87b, and preserved in the first packed native and `failed_neck_collar/`.
These historical renders are not the current review.

## Reproduce and verify

`probe.py` inventories actual source/rejected visibility, masks and anatomy.
`prepare_recipe.py` derives the scoped recipe from the frozen R86 fitting code.
`build.py` loads the preserved R85 source, fits only the added donor garments,
and saves a new packed native without overwriting any prior candidate.
It protects all original mesh/UV/weight/shape-key data, material graphs,
actions, object states and five original equipped idle phases after reopening.
These are preservation checks, not a guarantee of garment fit in every action.

`probe_neck.py` measures the head's actual lower boundary. `correct_neck.py`
adds the contour continuation in a separate packed R87b native and hides the
rejected collar. Its save/reopen guard protects all 126 preexisting meshes,
138 material graphs, 24 actions and original humanoid rest/pose state. The
top boundary matches the original neck with zero position error. These are
current static preservation checks; the five idle phase checks above belong
to the unchanged full-outfit source, not a new full-action neck certification.

`diagnose_scope.py` measures actual saved R86c and R87 natives: full Torso visibility,
boot-toe orientation and nonempty original neckline restoration. Its RED/GREEN
receipt is a bounded scope/orientation regression, separate from visual review.
`verify_cached_scope.py` verifies hashes and completes the gate using the original
rest ankle origin, whose rig is preserved after reopening. `audit_anchored.py`
can regenerate it with three fresh Blender scene loads. The first audit
incorrectly compared boot-toe Y with the global origin rather than the actual
ankle at Y0.087500; its failure and diagnostic are preserved. The correction
is53.63mm forward of the ankle, versus the rejected92.44mm behind it.
No model, camera or source evidence was changed to make this test pass.
`render.py --quick` produces the current review's four frames: mounted quarter,
and rider front/side/back, through the existing native Cycles sprite lights.
The optional full mode supplies eight mounted and four rider directions;
`--resume` accepts previous frames only with the same native and PNG hashes.
Horse/tack are hidden
in memory only for labeled inspection views. The detailed private bow is also
substituted in memory only, following the original hash-pinned R74 setup.
`compose_quick.py` arranges the four current real PNGs and an exact-camera
rejected/current front comparison. `compose.py` handles a full 12-frame review.
Neither paints sprites or team masks. Always await renderer completion and its
receipt before composing; `review.ps1` implements this for full review runs.

Run the existing shared headless wrapper with absolute script paths, Blender4.4
and two low-priority threads. No game, Steam or desktop control is involved.
Use the bundled Python with `-X utf8` for composition and packaging. Source
paths and hashes are in the receipts. The review backup is private and retains
the inherited assets' separate provenance; it is not a public asset package.

Author approval pending. Full action fitting, variant/gallery propagation,
sprite export and game integration remain open.
