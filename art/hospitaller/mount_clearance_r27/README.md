# Mounting Clearance R27

State: PROPOSED partial mounting trial, not completed clearance. No complete
action authority is promoted. R26's author-approved seated standing-relative
sword angle remains protected. There is no dismount change or game export/install.

## Visible Change

Trial E preserves the standing-relative carrier rotation over the complete
mount, rather than adding another roll or moving the hilt behind the rider.
It tests a small outward belt movement during the climb, a coherent lower/forward
shield pickup with the torso/shoulders moving with both arms, and a bounded
approach elbow guide. The stored board matches the actual corrected frame-101
forearm and then follows it; pickup does not switch between unrelated transforms.
Recovery finishes before the lance pickup. The rider keeps the original flat
saddle-palm world targets through their support windows and the stirrup foot targets.

The actual input is R26 A, whose unchanged body motion is R24 L. R26 C2 supplies
the later pelvis-fitting pattern and accepted seated left-elbow correction, not
whole-action approval. Original R23 cloth is transported rigidly through the
changed chest frame at integer phases. That preserves old folds; it is not newly
baked cloth physics and does not resolve all clothing contacts.

## Checked And Unresolved

Fresh-open checks preserve 196 base meshes/UVs/weights, all 48 original actions
and the 78-bone rest rig. A separate semantic shader/packed-image scanner preserves
all 209 materials and 47 packed images with no missing comparison coverage.
The 287 half-frame samples measure zero chain gaps,
finger basis drift below 3e-7, standing-angle matrix error below 4.2e-7 and
endpoint attachment error below 4.8e-7. The whole contact-target comparison
differs by up to 0.00427 in matrix entries at interpolated phases; that is not
exact continuous palm/foot preservation. Maximum native half-frame rotation
step is 18.88 degrees; a number alone does not establish fluidity or anatomy.

The sheath remains at least 30.46 mm above ground. Full integer surface checks
still find sheath/hilt against body/drape or stored shield in 94 of 144 phases.
The contact gate FAILS. These surface tests do not assess containment, margins,
all garment contacts or clinical joint limits. Do not call this a finished action.
Full production-material four-angle clips and matched before/after evidence
are for author review of the actual motion and to locate the remaining problems.
Six fixed phases from three unobstructed material-rendered views expose the full
arm chains, saddle and belt with cloak/mantle/shields hidden only for that proof.
This visibility switch was added after the complete render; the default rendering
and camera path are unchanged. It does not establish garment clearance.
Visual review also shows weak/grey cloth appearance and less-readable torso
heraldry during early ascent in both the source and candidate. Saved material
preservation is not proof that this inherited moving appearance is correct;
its coordinate/paint behavior needs a separate inspection, not a lighting guess.
The loop includes a final-pose hold, then resets to standing: it is not dismounting.

## Retained Failures

A/B/C unsaved tests stopped at original fixed-length arm reach. D completed but
rotated the stored board into the sheath because its shoulder frame did not move
with the lower pickup; it is unselected. E uses a coordinated trunk reach.
The first translation screen mislabeled offsets as world metres by dividing by
object scale rather than inherited hip scale. Corrected scripts use the actual
hip scale. Old screens remain private diagnostic history, not current fit evidence.
Transfer selection now explicitly excludes the lance's swallowtail pennant.

A proposed single-render team-mask AOV was not used: Blender 5.2's file-output
configuration rejected the two test setups before rendering. The final scoped
renderer retains the existing neutral/emission-mask Cycles path and native tint.
CPU use is explicit because the GPU was already near capacity with other work;
no other processes or renders were stopped. Source 24 fps is review timing,
not verified game carrier timing. No live simulation runs in this candidate.

Private scene binaries, raw frames and failed probes stay outside Git. Human
mounting reference provenance is inherited from R21's WSU diagrams; installed
UAL/KayKit discovery contains no Mount clip. Paid rider and horse CC BY-NC-SA
release restrictions remain unchanged.

## Replay

Use Blender 5.2 with the exact R26 A scene, fresh private output, native palette
JSON and a supplied font. Do not overwrite the protected checkpoints.

```powershell
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/build.py -- --scene $R26A --controls art/hospitaller/mount_clearance_r27/controls.json --out $Out
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/audit.py -- --source $R26A --candidate "$Out/crusader_mount_clearance_r27.blend" --build "$Out/build.json" --out "$Out/audit.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/assets.py -- --source $R26A --candidate "$Out/crusader_mount_clearance_r27.blend" --out "$Out/assets.json"
& $Blender -b -t 4 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/render.py -- --scene "$Out/crusader_mount_clearance_r27.blend" --out "$Out/review-raw" --step 3 --views front_left left back_left right --device CPU --samples 16
& $Python art/hospitaller/mount_clearance_r27/compose.py --raw "$Out/review-raw" --out "$Out/review" --palette $Palette --font $Font --before $R26C2MatchedRaw
```
