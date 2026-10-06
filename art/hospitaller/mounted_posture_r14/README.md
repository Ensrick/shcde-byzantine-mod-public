# R14: Mounted Fit Review

State: **PROPOSED**, static review only. Author verdict remains empty. No image
generator, game launch, desktop control, runtime change or sprite installation.
The R13 packed source is protected by DESIGN.md; all its original meshes remain
unchanged as preservation checkpoints. New fitted copies are independently
selectable. The source horse, barding, saddle and gold helmet appearance stay fixed.

## Fit Method

The native Mixamo skeleton keeps its hierarchy, bind matrices, lengths, original
finger poses and unit scales. The trunk is more upright; the lance arm is lowered
and the shield-side arm supports a larger heater. Foot positions remain at the
existing stirrups, with their prior foot orientations. Those observations do not
certify stirrup/sole contact, saddle balance, clinical joint ranges or a riding gait.

Named bone-local object attachment frames are stored in the candidate and checked
after reopening. The original right-palm lance calibration follows the hand;
finger enclosure has not been requalified. The new heater's leather forearm band
and hand grip return to its actual wooden back. Heater attachments disappear when
either other shield is selected. A static surface search limits board clearance;
excessive stand-off stops the build rather than treating a detached shield as done.

The original skirt's leg skinning folds broad cloth/mail faces through bent thighs.
Only those garment regions receive added topology and a seated panel fit. Bind-space
angles retain the original panel order; mapping already distorted pose-space angles
produced folded faces and was rejected. Native inverse skinning puts the fitted
positions back into the derived body mesh. Legs, trousers, boots and fingers are
not reshaped. The mantle/cape retain fabric UVs, materials and the nine cross/pattern
choices, but their derived frozen geometry is pose-specific, not a cloth-motion bake.

The mantle's side hems are raised for the lowered carrying arms. Its evaluated shell
is triangulated before fitting: leaving quads to retriangulate after deformation
reintroduced six right-arm crossings on fresh open. The rear cape is kept behind
the sleeves and skirt with a monotone depth mapping, preserving shell separation.
It still needs an animated attachment/drape review before any mounted rendering.

The inherited body cloth mask overlapped the left glove's UV islands. A direct
face/UV comparison found all 131 original left-hand faces and UVs identical in
the fitted body. Only derived body materials now gate that cloth signal with a
named corner attribute, excluding the real hand regions. Original leather
diffuse, UVs, source materials and cloth colors are retained; white crosses are
not painted onto gloves. The isolated glove mask must render fully black.
Unused appearance choices need explicit fake users: bank metadata is not a Blender
datablock reference. Fresh-open selection caught discarded unselected materials;
all nine derived body materials are now retained before saving.

## Evidence And Limits

`audit.py` requires nonempty anatomical regions, uses evaluated geometry, BVH
candidates and segment/triangle narrow-phase crossings. The Downloads review has
both legs, front/back/sides, unobstructed posture, the equipped rider and an
explicitly isolated real shield/left-arm view. The latter is attachment evidence,
not proof of clearance against hidden surroundings. Full equipped views accompany it.

`verify.py` checks all 92 original mesh fingerprints, native bind matrices, original
fingers, the horse rig/transforms, 108 appearance combinations, saved attachment
frames, board-band endpoints and the real lance axis. Source raw preservation is
different from evaluated rider preservation: the rider's pose intentionally changes.
The other two shield meshes are preserved, but their fit in the new arm pose is
not certified by the appearance-selection check.

Cycles uses the inherited lighting, Standard/None, exposure zero and 32 CPU samples.
The inherited native shader formula is applied using the game's exact red/blue RGB.
Beauty/mask alpha, tint formula and zero-mask pixels must match exactly. Native
views use 57.37 pixels/metre, with untouched 1x pixels and nearest 4x enlargement.
The 40 mm studs span 2.2948 pixels before foreshortening; that is not an eight-facing
visibility guarantee. No atlas frame budget, moving-cloth, attack/gait or runtime
acceptance is claimed. Intersection checks do not establish volume containment,
coplanar contact, grip enclosure, whole-body mesh strain or physical attachment.

Five small Blender fixtures cover crossing/disjoint triangles, empty selectors,
unreachable limb targets and fixed-length reach. The original R13 scene is also
the known-bad local contact regression, not a quality reference.

The final static candidate has zero selected crossings for skirt/leg, mail/leg,
cloth/mail, arms/hands against mantle/cape, and heater against the full body,
helmet, lance and both garments. The baseline had 28 cloth/leg, 68 mail/leg,
277 right-arm/mantle and 336 right-arm/cape pairs. Original fingers are exact;
the lance axis is 0.000552 mm from its saved right-palm calibration. The enlarged
board is 0.6345 by 0.9788 m. Its minimal search adds 22 mm to the 95 mm starting
forearm offset, rather than the rejected 195 mm stand-off. Full numbers and
nonempty region coverage remain in the private reports and manifest.

## References

Workbench doctor succeeded. The current Hospitaller route and local Riding source
search contain no suitable installed mounted clip. No on-foot donor was called a
riding animation. The [BHS written riding-fit guidance](https://www.bhs.org.uk/media/mczlj0il/bronze-ride-fit.pdf)
supports a balanced, upright seat; it is not an inspected medieval lance/shield
motion donor. Existing purchased rider/gear assets supply authored source geometry.
Earlier AI edits are preserved checkpoints, not proof that the fitting method works.

Purchased rider private-use provenance and Kenchoo horse noncommercial restrictions
remain inherited from R12/CREDITS. Packed scenes and review images stay local; this
round adds no permission for public licensed binary redistribution.

## Reproduce

Pass paths as arguments. Headless Blender 5.2 runs `build.py -- SOURCE FRESH_FOLDER`,
then `audit.py -- CANDIDATE REPORT` and `verify.py -- SOURCE CANDIDATE REPORT`.
Run `render.py -- CANDIDATE FRESH_RENDER_FOLDER review`, `native` and
`attachment_detail` separately, into `review`, `native` and `attachment_final`
folders. The baseline uses `smoke` at the same four cameras. `compose.py` takes candidate
folder, baseline folder, native palette JSON, fresh output folder and font path.
Run `test_fit.py` in Blender. After inspecting and copying the four review PNGs,
`assemble_manifest.py` takes repo root, scratch root, candidate folder, baseline
folder, source scene, palette JSON, font and Downloads folder. It verifies the
input hashes and check receipts before creating a fresh manifest.
Full private reports, trial scenes and render inputs
are hash-recorded in manifest.json; large probe dumps are not committed.
