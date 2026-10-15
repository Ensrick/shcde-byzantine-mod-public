# Cloak clasp seating C — author review

Author clarified that the cloak clasp rests oddly/not flat after the mostly
fixed shoulder. The prior F shoulder skin correction is retained; this is not
blanket approval of that complete source or a new game build.

Current native C is
`_work/native_C/Cataphract_Forward_Flat_Clasp_C.blend`, SHA
`d1f907d30e2a3ce805f8a03623e9987859569a5b702af9ff56a87e49927e87fd`.
Exact F input, actual local planes, failed static A audition and surface B
reference are pinned by probe.json, fit_probe.json, preview_contact.json,
surface_fit.json and candidate_receipt.json. Original scenes remain untouched.

Only the separate gold clasp changes: the face remains64mm across, depth is
reduced from12mm to4mm, and its local transform follows49 fixed barycentric
anchors on the actual armor surface. No disk mesh/UV/material is rewritten.
All other meshes, source actions, rig controls/rest, hands/cuffs, source F
27-vertex shoulder fix, horse and native cape/plume caches are preserved.

The fixed chest-only audition lifted as the underlying mixed spine02/03 armor
bent. Current C has its own local transform action,
`Cataphract_R115_Clasp_Local_Armor_Surface_Only`, with201 half-frame samples,
continuous-sign quaternions and linear interpolation. Keep that action active;
chest parenting alone does not supply the surface-follow correction. Source
motion and timing remain the original2.5seconds at40fps.

Fresh saved readback covers401 quarter-frame poses, actual17 back-face vertices
and center rays, and actual clasp/torso triangle overlaps: zero crossings;
transform fidelity below0.00061mm, unchanged F torso evaluation exact.
All119 other object attachment/state contents and original assets match. JSON
tuple/list differences are explicitly recorded, not ignored physical changes.
The normal-read regression reproduces and rejects the old temporary-matrix alias.

The disk is rigid over curved/engraved armor, not conformed into a flexible
garment. Actual back-face clearances vary3.20..16.06mm over the finite audit;
that range is disclosed rather than claimed as zero gap or universal flushness.
Complete production-material views determine whether it looks suitably seated.
No continuous collision guarantee or certification of other actions/outfits.

Review `clasp_seating_close.mp4`, `clasp_seating_quarter.mp4`,
`clasp_seating_whole.mp4` and `clasp_before_after.jpg`. Complete native decoded
views and the actual self-review record accompany them. Author verdict pending.
No sprites, game/runtime/dependency changes or desktop control.

Reproduce the saved checks/review with the existing headless Blender4.4 runner:
`pwsh -NoProfile -File art/cataphract/production/r115/run.ps1 -Script clasp_seating/check_render.py -Tag <fresh-tag>`.
Use a new owned output area after preserving existing evidence; the runner/media
refuse log/output overwrites. Do not blind-copy these local matrices or anchor
indices to another native source, armor topology, pose binding or shield loadout.
Refit against that actual surface and retain original hands/actions/cloth.

The first complete in-game test remains one approved appearance and both
weapons, followed by cosmetic variant pools. This is a source-art proposal,
not an installed or game-accepted Cataphract.

## Author verdict2026-10-14

Shown C correction **3D-APPROVED**: “Great, what's next?” Exact native/media and scope are in author_approval.json. Earlier pending text remains historical. Continue source consistency/export preparation; installation and game acceptance remain pending.
