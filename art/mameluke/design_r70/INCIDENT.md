# R70 development checks, 2026-10-08

No candidate has been installed or shown as approved. Source scenes are intact.
Mandatory engineering/failed-change review was read before correction.

## Original underlap preservation gate

The first full body recipe removed the original saddle underlap's idle shape
keys while rebinding it to the falling torso. The raw asset preservation gate
correctly rejected this fifth changed mesh; only four horse cloth surfaces were
allowed to derive death-specific physics motion. Exact recipe and logs are
retained as build_body_rejected_underlap.py.txt and body_rejected_underlap.*.txt.
No failing scene was saved or packaged. This is a development failure, not live
QA. Every other protected original mesh remained unchanged.

Correction: retain the original underlap and all its shape keys, hidden only in
this new review scene. Create a separate explicitly named death underlap from
its evaluated initial control surface, with the same UV/material/thickness and
a torso attachment. Keep the original four-mesh allowed-change gate unchanged.
Rerun that same whole original-mesh comparison; no expanded exemptions.

The candidate also evaluates its timeline at each actual bake phase so the
garment and pose clocks remain synchronized. Final native geometry/guard,
equipment contacts, saved-file motion and complete visual review are required.
The new underlap attachment remains a prototype until those checks and review.

## Full render drive

The corrected body passed the unchanged original-mesh gate and reached save,
but Blender failed with `No space left on device`. D: has zero free bytes;
C: has approximately 86GiB free at collection. No native scene was produced
in the owned R70 output directory; the two captured donor NPZ files remain
intact. Failed save recipe/log are retained as build_body_rejected_full_drive.py.txt
and body_full_drive.err.txt. No other chat's files were deleted or moved.

Only new R70 outputs are redirected to
C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r70/.
Original D: donor scenes/captures and source hashes are unchanged. Rerun the
body stage and verify actual native save/reopen before further simulation.

## Object shader assignment loss

The body preview showed steel horse skirts instead of the source's ruddy/gold
finish. Original shader values passed, but that gate missed object-level material
overrides: rebuilding the evaluated control mesh and clearing its data material
list discarded the OBJECT-linked assignments. The gray draft/receipt and exact
builder remain preserved; its 385 actual saved body/control samples passed,
so this correction must not re-author movement or geometry.

restore_material_bindings.py reproduces exact source binding mismatches (RED),
restores the original slot links/materials, saves/reopens a separate scene and
verifies bindings, all geometry hashes, shader values and complete action-curve
signatures (GREEN). The builder now preserves and checks object bindings too.
Dense motion evidence remains tied to the original geometry-check scene; the
corrected scene must prove identical curves/meshes after its real reopen.
Complete equipped geometry and material renders still remain necessary.

## Expanded grip envelopes launched released props

The first equipped saved-scene probe rejected the shield and saber: they left
the 24m floor and fell below it. Preserve props_native_raw_rejected.npz,
props_recipe_rejected_physics.json, scene_receipt_rejected_physics.json and
probe_equipped_checks_rejected_physics.json. The rejected scene remains intact.
An independent falling cube in the exact physics setup settled on the floor;
held keys were continuous. The floor and key interpolation were not the cause.

A one-variable old-body control removed only expanded glove hulls. The shield
settled at [3.179,-2.185,0.059] and saber at [0.872,-1.736,0.023], compared with
the shield leaving the floor by more than 100m. The closed convex grip envelopes
filled the curled hand space and produced artificial depenetration impulses.
This control is diagnostic, not a valid final animation or clearance certificate.

The new simulation suppresses those envelopes only during the grasp/release,
restoring hand collision at frame20. Visible mittens and finger bases are never
edited or hidden. The actual rendered board/blade/handle versus equipped actor
must be checked independently. Intentional grasp contact is distinct from blade
or board penetration and cannot excuse contact with horse, neck or armor.

The equipped probe also caught two recipient-specific fitting omissions: the
curved saber entered the neck during the donor's lance-carry pose, and hip gear
was omitted from floor fitting. adapt_kit_pose.py derives a separate candidate:
all five guarded right-arm controls transition from the current approved saber
ready pose to the complete donor fall; original fingers and joint bounds stay.
Whole-rider floor fitting includes rendered hip-case/scabbard/bow curves and
vertices. Original scenes remain intact. Complete saved and visual checks remain
required; root lift and the altered arm transition are not author-approved.

## Dense saved check rejected the first fitted kit

The complete 465-phase check, including intervening half frames, rejected nine
phases. The actual receipt is retained as equipped_saved_checks_rejected_wrap_floor.json.
The saber touched the helmet wrap at32.5–33.5 and the stowed bow/string near39;
the shield dipped up to7.815mm below ground between integer physics keys.
The first sparse probe missed these. No ready state or author approval applies.

The own physics scene now includes actual recipient helmet/head/wrap and hip
gear, including the stowed bow, as conservative collision envelopes. The shield
and saber then receive a separate bounded rigid Z fit at465 half phases: maximum
11.323mm on this candidate, with a30mm hard stop. Eight actual native evaluations
verify the static prop surface cache before fitting. It does not rotate, translate
XY, reshape or hide the shield, blade, body or equipment. Actual saved contact,
floor, hold and visual checks remain required after the fit.

The checker now records failures during progress. Its rigid geometry cache is
restricted to undeformed mesh data/static modifiers, proven at eight native
phases against actual geometry/topology; world transforms still evaluate each
phase. The first cache run stopped before any validation because the native
blood pool starts at zero scale and its matrix cannot be inverted. Singular
objects now retain the ordinary actual surface path; neither their growth nor
the geometric gate is changed. The original failed log remains in the wrapper's
mam_r70_complete_kit_saved_checks logs. No delivered scene was edited by that run.

The full first fitted receipt also records saber contact with the stowed bow
and string. The final collision setup includes that bow envelope. In addition,
check_render_bow.py verifies465 phases using the real local render-only bow
substitution, including floor and all released props; the saved placeholder
alone is not proof about different rendered artwork. The model remains local
and is not embedded or redistributed. Its first cleanup call failed because
the general strip helper also matched an inherited unrelated helmet gear tag.
That read-only run saved nothing. Cleanup now restores only the own bow pointer;
protected unrelated assets remain unchanged. Actual scoped rerun passes465.
