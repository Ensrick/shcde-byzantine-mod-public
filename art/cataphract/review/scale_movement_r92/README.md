# Scale armor movement and gilding R92

Author requests walking and galloping previews of the shown R91 matching scale rider/horse outfit, and a gilded variant. Static R91 appearance accepted in `../horse_scale_r91/author_approval.json`. This does not approve motion combinations or gold automatically.

Appearance source: exact R91 native scene. Motion sources: approved R77 complete walking and R78 complete **canter**, each128frames/40fps (3.2seconds). Existing fast clip is canter, not a newly authored gallop. Earlier source-specific fractional canter armor contacts remain documented; the movement sources are never overwritten. R81 corrected shield elbow bases and actual carrier relation replace only the two left-arm controls/attachment in separate candidate action data. Original fists/rest rig, right-hand weapon and all other body/horse channels stay protected.

Full original Nordwar scale torso/boots use the existing mounted bind and original PBR shaders. Current smaller/lower helmet is attached to the preserved Head bone. Matching R91 horse shaders replace only the active five metal slots, including the native simulated front/rear surfaces. Their existing heavy armor physics caches, geometry and leather edges stay intact. Gilded materials are native shader variants selected by their original metallic map: preserve original wear luminance and mix a warm gold tint only on metal. Original texture pixels, roughness/normal maps, leather and team materials remain unchanged; helmet metal matches the gilding. Original gold mace is retained as the alternate finish.

The current R90 cape topology/material and clasp are carried into the moving outfit. R90's static drape was made with Blender Cloth. The action cape uses the approved R77/R78 caches, fitted only at its sewn shoulders with a constant chest-local offset. The free255 vertices retain their original source movement. Walking inherits R52's native Blender Cloth cape/plume, explicit loop closure and temporal filtering; canter inherits R54's PBD cape and damped spring-chain plume. Plume caches follow the current helmet's moving frame and measured mesh-space resizing. These are preserved prior solves, not newly converged native Blender Cloth action solves. Fresh dynamic Cloth trials failed to settle and are retained under ignored `_work`; they are excluded from the candidate. Measurements do not certify universal anatomy/contact freedom.

Reproduction from root, one owned hidden process at a time:

```powershell
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage shield_reference -Gait walk
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage build -Gait walk
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage transfer_cape -Gait walk
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage cape_root_fit -Gait walk
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage check_samples -Gait walk
pwsh -NoProfile -File art/cataphract/review/scale_movement_r92/run.ps1 -Stage render -Gait walk
py -3 art/cataphract/review/scale_movement_r92/compose.py walk
py -3 art/cataphract/review/scale_movement_r92/audit_all.py walk
```

Repeat with `canter` and distinct tags. Current action source receipts are resolved explicitly; the old unresolved workbench route snapshot does not override them. `doctor/routes/sources` were run. These are outfit-motion previews, no new combat donor or export route.

`build` now captures the raw 52-vertex plume cage separately from its 222-vertex evaluated surface. `native_keys.py` rejects any mismatched vertex buffer. `check_samples` reopens the candidate and compares the evaluated plume against the source evaluated surface transformed through the helmet, horse bone matrices against the source, and the cape's raw surface against the fitted cache. Production smoothing is applied once. Existing failed walk transfers were repaired by `capture_plume` followed by `fit_plume`; those repair stages are not needed for a fresh build.

The scoped runner uses isolated preference files and one logical CPU core. A BelowNormal job was effectively starved by concurrent100%CPU work; this job alone uses Normal priority within that single-core budget. No shared renderer/settings or other processes are changed. Existing log names refuse overwrite; preserve a failed log before rerunning.

Preview rendering uses scoped Cycles OptiX on the available RTX3080Ti,24samples (64 for the gilded close-up). This keeps the same native shaders/lights while avoiding a long CPU backlog. The initial partial CPU frames are retained under `_work/cpu_partial_renders`; no shared preference files are saved. Final receipts identify the actual renderer.

The shield mount is measured with R91 as the primary open scene. Bone parenting explicitly compensates for the forearm bone's tail before applying that measured relative matrix. Render preparation checks the actual carrier matrix at all64 sampled phases. The first render exposed a displaced shield from an appended-rig reference; failed frames/logs are retained. This attachment repair preserves mesh/UV/skin and hand geometry.

The full-surface static cape offset is an intermediate trial, excluded from final review: it collided with rear armor during movement. `cape_root_fit` applies that fit only at the sewn shoulder row (15 vertices) with half weight on the next15;255 free vertices retain the approved source coordinates/motion exactly. Walk repair checks65 phases:0 cape/rear-armor and0 cape/tail-closure surface crossings; remaining torso contacts are not claimed clear. Original rejected whole-drape fit and images are preserved. Complete visual review remains separate from these finite surface tests.

For a later exporter, each affected object carries `R92_gilded_slots`, a JSON array of material names in original slot order. Assign those named native materials to the object's slots to select gold; retain the original steel slots for steel. Gilding changes shaders only, so geometry, animation cache, team-color materials and weapon/shield choices stay independent. This review does not implement the game variant pool or certify any other action/loadout.

Status: **PROPOSED author review**,2026-10-10. Two checked native scenes;513 Cycles images including the gilded close-up; eight complete64-frame movies decoded and all512 frames inspected at quarter/side/rear views. `self_review.json` identifies this as an agent self-review, not independent or author acceptance. Scene/native/media hashes and scoped script syntax pass; the delivery board validates. `native_backup_manifest.json` records two hash-verified separate native checkpoints; their local location is in ignored `_work/native_backup_location.json` (original texture dependencies retained, not a portable distribution).

Both final cape loops close exactly at the recorded endpoints. Reopened65-sample checks preserve horse matrices exactly; maximum displayed-plume errors0.920micrometers(walk)/1.038micrometers(canter), raw-cape errors0.060/0.117micrometers.64-phase cape surface checks report0 front/rear armor, tail closure or cantle crossings; torso shoulder-fold contacts remain(max166 walk/195 canter). Original source fractional canter horse-armor contacts and existing shield handle offset remain documented. These finite checks do not certify continuous motion, containment or other combinations.

Shown scope: complete scale outfit, steel/gilded, mace, darkerBlack horse, white floral small round shield. Other actions/shields/lance/coats, runtime variant pool, sprite export and game installation/acceptance remain open. No desktop/game actions. R91 static verdict stays separate in its `author_approval.json`; motion and gilding await the author. Failed trials are retained in `INCIDENT.md`; use one primary native scene per process.

Author verdict 2026-10-10: **3D-APPROVED shown walking/canter and gilded finish**, “Great, it looks good.” See `author_approval.json` for exact source commit/native hashes and limited shown scope. The earlier proposal/self-review remains the historical pre-verdict record. Other actions/loadouts, sprite export and game acceptance remain open.
