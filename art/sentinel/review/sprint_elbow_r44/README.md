# Sentinel sprint elbow and posture R44

Author: "His right arm needs a natural bend in the elbow, it's sticking straight out making his hand wave oddly. Reduce his forward leaning by another 16 degrees."

Protected source: `D:/CodexArtReviews/sentinel_sprint_posture_r43/Sentinel_Sprint_Posture_R43.blend`, SHA256 `d9cc419b0f781e328f387011e444033ee7879bdc319e66828f2aded04b2dbbc4`. Separate action `Sentinel_Sprint_R44`; preserve all187 source actions/assets, native modes/rest/geometry/weights/UV/materials, all wrists/fingers, left bow mount, complete hips/legs and original2/3second sprint cadence. R41 walk remains unchanged. Author verdict pending; no sprites/runtime/install/game input.

Solve actual pelvis-to-chest pitch down16degrees at every key, producing about12degrees mean lean. Use spine_01 to moderate the source chest counterrotation before the pitch solve: apply90percent of the measured shoulder yaw as an opposing world-Z turn. Final shoulder yaw retains roughly -8 to+10degrees; the source was about -29 to+29degrees. This keeps the bent arm beside the chest instead of driving it through the quiver. Only spine_01, upperarm_r and lowerarm_r locals change.

Fit a connected fixed-length right arm with a positive55degree elbow hinge, smoothly varying34–46degree forward upperarm inclination and .78 outward/down ratio. The normalized lateral hinge axis stays perpendicular to the upper arm; original wrist and finger locals remain intact. Experimental low carries intersected the quiver at midcycle; diagnostics are retained under the external D: review directory. No experimental quiver repositioning is included in the final candidate.

Headless Blender4.4,2threads. Commands: prepare, build, rebake, fresh, scope, audit, proof, clips. Nine evenly spaced equipped recipe keys plus seven known offending neighboring keys precede bake; fresh saved native checks cover65keys for assets/modes/pose/length/fingers/loop/steps and129keys/midpoints for arm/body/quiver, bow/string, sole support, plant drift and scope. Complete32phase six-view production pixels and fixed-camera before/after are inspected separately. Right view places the free right arm closest to camera (+90degrees); left uses -90degrees. Original donor Sprint_Loop and its human-authored provenance are inherited from R42.

Checks cover sampled geometry and motion only. They do not certify continuous collision, physical balance, cloth simulation, every leg/skirt contact, game metre-to-tile root calibration or live game acceptance.
