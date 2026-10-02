# Sentinel second round shield R8

Request: show another downloaded round shield on the same Sentinel.
Keep R7 as an option, without treating "That's not bad" as final approval.
Baseline R6 scene SHA256: 2c0adb4895a0a3a3daf9a29544b9f8465a6ed25a240aa9caca7407c304808dd4.
Inspect Downloads/VikingShield.obj and its separately downloaded texture archive.
Allowed change: alternate rigid back shield and mount/materials only. Preserve
R6 pose, body, fingers, original actions, helmet, bow and quiver. Preserve donor
geometry/UVs, scale uniformly to the same 55 cm diameter for comparison.
Confirm source boss versus rear grip and shallow profile before mounting. Use
source orientation proof, nonempty selection, back/side/front/three-quarter
Cycles renders and selected static collision checks. Author review pending;
motion fitting, sprites, deployment and source redistribution not part of this.

## Result

The distinct downloaded `VikingShield.obj` has four parts: curved wood board,
shaped rim, larger boss and rear grip bar; 669 vertices / 1,144 faces. The source
OBJ front is +Z and up +Y. Blender's OBJ import maps front to -Y and up to +Z.
Source proof confirms boss outward versus the rear grip bar and the curved board
profile. The matching 2k archive supplies `Viking_Shield_1` base color, metallic,
roughness and OpenGL normal maps. Original UVs, topology and vertex positions
are exact; source axis transforms retained, uniform diameter set to 55 cm.

This is a separate source from the Varangian's `Blend.zip/Shield.blend`. Its
creator/page/license are not confirmed by the inspected OBJ/MTL/texture archive;
no inherited attribution is assumed from the shared "Viking Shield" title.
Local packed candidate and prepared source are ignored; only scripts and rendered
review evidence are committed. Raw source SHA256 and texture archive hash are in
`manifest.json`. R7 is retained as the red option, not overwritten or approved.

The R8 shield follows `spine_03`, with the same R7 world board center and 10-degree
tilt. Fresh reopen checks preserve all R6 meshes, pose/fingers, skeleton and keys,
and find zero triangle surface pairs between shield parts and selected body,
armor, arms, legs, helmet, quiver/strap and bow. Closest sampled shield vertex to
quiver strap: 9.10 mm. These checks cover frame 1, not motion, containment or support
pressure. Source stance and inherited bow/forearm fitting remain under review.

Run `run.ps1 probe.py`, `run.ps1 build.py`, `run.ps1 audit.py`, `run.ps1 review.py`,
then Python `compose.py` with Pillow. Inputs: original OBJ/MTL copied to ignored
`_source/`, 2k texture archive extracted there. Rendering uses the local R6 dressing
adapter and atlas-path Cycles lights/materials; shared renderer/runtime untouched.

Repeatable lesson: after appending source objects from a library, `matrix_world`
may be unevaluated. The first in-memory mount lost OBJ's axis rotation. Use the
stored source `matrix_basis` for unparented source objects and inspect the fitted
profile; R8 preserves that basis without baking/reorienting the mesh vertices.
