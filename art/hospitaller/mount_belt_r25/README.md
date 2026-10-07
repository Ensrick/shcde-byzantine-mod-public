# Standing-Relative Belt Sword R25

State: PROPOSED, author verdict REJECTED (2026-10-07). The author rejected the
forward displacement and requires correct fitting during mounting, not just at
the seated endpoint. F is not an authority for the next action. R26 records the
standing-angle diagnosis and failed clearance trials separately.

This is one mounted equipment correction, not an approval of the
complete mounting action, cloth, dismount or game sprites. R24 L remains the
motion/appearance authority; standing R10 supplies only the requested hip-relative
long-scabbard orientation. DESIGN.md records the author's words and exact sources.

## Fitting

Both reference scabbards have the same 29 vertices, mouth and tip coordinates.
R21 had introduced a different nearly vertical fitting at the back/outside of the
hip. R24 corrected its quarter-turn blade-plane roll but not that fitting.
R25 measures the standing hip-to-scabbard matrix and transfers its entire rotation
to the current hip carrier. The standing rotation already has the outward-facing
blade plane; adding another quarter-turn would be wrong.

Copying the standing translation verbatim intersects the seated tabard and saddle.
The selected F uses an explicit constant native hip-frame clearance translation
`(.55, 0, .36)` from that standing frame. This is not an exact standing-position
match. The mounted rig's scale is .4; the hip frame is Mixamo Y-up, not world Z-up.
The final scabbard mouth moves from `(.390, .163, 1.862)` to
`(.385, -.271, 1.746)` metres in the seated frame. Its hilt is forward of the hip,
with the standing tilt retained; it no longer points back over the rear seat.

Only the carrier's matrix_basis changes. Its hip bone parent, unchanged local
sword blade/grip/guard/pommel transforms, geometry, scale, animation actions,
open-palm support, equipment pickup paths, horse, materials and frozen cloth remain.
The carrier and sword are rigid gear attached to the rider's hip, not the horse.
This does not model new physical sword-belt suspension straps.

Bone parenting includes a rest-tail offset. Assign the desired world matrix from
the measured hip frame, evaluate and reassign, then verify the resulting relative
matrix. Do not place the measured frame directly into matrix_basis. Keep the
carrier visible in the audit: hidden bone-parent objects can have stale matrices.

## Checks And Lessons

The reopened audit hashes every original mesh, action, packed image and rest bone,
checks every other object's local transform and parent, and compares all rig bones
at 287 half-frame phases. It verifies the rigid hip-relative fitting and measures
the changed scabbard's lowest geometry point. Exact values are in manifest.json.

Separate actual triangle-crossing checks compare the sheath and all four sword
parts with every visible mesh at thirteen phases, including the seated endpoint.
They do not prove continuous, containment, thickness or full garment clearance.
Unchanged non-sword cloth defects are not cleared by source preservation. Any
remaining transition contacts are reported, not waived by the seated result.

Trial A rejected exact standing position transfer. B's still looked plausible but
its grip crossed the outfit and shield during the climb; its incomplete render
was stopped. C moved outward but the measured crossed body vertices identified
the left forearm, not the torso. D/E tested backward/lower fits and encountered
the left upper arm or pommel; further lowering would put the standing tip below
the ground. These trials are private checkpoints, not approved alternatives.

The method then changed to actual body-region diagnosis and bounded surface
screening. A thirteen-phase BVH candidate screen was followed by exact seated
crossing searches. BVH candidates are not called actual crossings; neither is a
search score called author approval. F is selected only after checking its actual
saved pose and complete four-angle encoded action. The exact seated search found
zero sword-assembly crossings with visible meshes. The reopened audit, not the
search alone, is the saved-file contact evidence.

F preserves 196 meshes, 48 actions, 47 packed images, 78 rest bones and 218 other
object transform/parent records. All rig-pose differences are zero at 287 phases;
the maximum fixed attachment matrix error is 1.10e-6. The scabbard's lowest
geometry point is 30.46 mm above ground. The reopened seated assembly has zero
crossings against visible meshes, but the thirteen-phase motion audit fails:
the new fit introduces shield, left arm, mantle, leg and stirrup contacts during
approach/climb/pickup. Those are new/changed sword contacts, not merely inherited
cloth defects. Keep F as a seated-angle review, not a clearance-approved mount.
Repairing those transitions is deferred; no change to body or pickup motion was
silently included in this equipment-only correction.

Both GIFs use the source production Cycles lighting/materials and native palette
tint. The complete action retains all cloth and shields. The matched three-angle
before/after close proof hides cloth and transfer shields only to expose the belt;
it cannot approve the outfit. All encoded GIF frames must be decoded and checked.

No new asset or donor clip was acquired. Existing WSU mounting diagrams remain the
human reference, not a successful AI animation cited as precedent. Inherited paid
rider/private review and horse CC BY-NC-SA restrictions remain. The horse object's
old CC0 name is not licence evidence. No browser, desktop, game or install changes.

## Replay

Supply the exact R24 L source, standing R10 source, native palette, font, Blender
5.2 and bundled Python. Use a fresh private output folder and one GPU renderer.

```powershell
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_belt_r25/inspect.py -- --standing $StandingR10 --mount $R24 --out $Inspection
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_belt_r25/build.py -- --source $R24 --inspection $Inspection --hip-offset .55 0 .36 --out $Out
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_belt_r25/audit.py -- --source $R24 --candidate "$Out/crusader_mount_belt_r25.blend" --build "$Out/build.json" --out "$Out/audit.json"
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_support_r24/render_detail.py -- --scene "$Out/crusader_mount_belt_r25.blend" --out "$Out/detail_raw"
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_mount_belt_r25.blend" --out "$Out/review_raw" --step 2 --views front_left left back_left right
& $Python art/hospitaller/mount_belt_r25/compose.py --raw "$Out/review_raw" --detail "$Out/detail_raw" --before-detail $R24DetailRaw --out "$Out/review" --palette $Palette --font $Font
& $Python art/hospitaller/mount_support_r24/inspect_media.py --review "$Out/review" --out "$Out/inspection" --font $Font
& $Python art/hospitaller/mount_belt_r25/record.py --out $Out --source $R24 --standing $StandingR10 --palette $Palette --font $Font --download-folder Crusader_Mount_R25_Updated
```

`probe.py` identifies crossed body regions at fixed phases. `search.py` preserves
the standing rotation and screens explicitly bounded constant translations;
`--final-only` runs actual seated crossing checks. Their private JSON is diagnostic,
not a substitute for the final preserved scene, contact audit or visual review.
