# R41 trim-matched scabbards and sword hilts — 2026-10-05

Author approved R40 equipment placement and requested scabbard color and
sword hilt metal match armor trim on every finish. Produce all ten designs:
warm metal, blue-grey, darker ruddy red, muted brass, charcoal; each gold or
silver trim. Source finishes are R33/R34/R37/R36, keeping every previous
checkpoint. Append only the thirteen accepted R40 carried kit objects.
Reparent to each existing pelvis and restore their exact approved world
matrices. Do not import the donor rig into the scene or edit anatomy.

Read each finish's actual horse armor edging palette from its trim shader;
do not infer gold from RGB thresholds on brass base armor. Copy native
equipment shaders and remap original albedo wear into those exact two trim
colors. Scabbard, original suspension rings and rolled bow-case lip match.
Native roughness, metallic and normal maps remain unchanged. Leather bow
case, straps, quiver and all cloth retain their approved materials. Original
packed maps are deduplicated by SHA256, never repainted or replaced.

## Stable hilt region

The native sabre has three disconnected mesh parts. The long blade spans
local X .00587–.85161 m; the hilt spans -.13534–.03384 m; its collar spans
.00560–.00855 m. A maximum-X < .04 m test labels the entire native hilt and
collar without selecting a single blade face. Store the nondeforming FLOAT
FACE attribute `Mameluke_Sabre_Hilt_R41`. Multiply this region by the native
metallic map > .45 so leather grip remains original. Only replace hilt-metal
albedo; the full blade keeps original color, reflectance and weathering.
Connected-component selection avoids a coordinate cutoff slicing the guard
or coloring the blade heel. No fingers, joints, vertices, UVs or weights move.
The visible sabre shares its original mesh with a hidden older sabre. Copy
only the visible mesh datablock before adding the hilt attribute; geometry
remains exact and hidden original objects retain their attribute inventory.
The first shared-attribute candidates are preserved as rejected checkpoints;
final scene names contain `Isolated_Hilt`.

Blender's library loader replaces entries in the assigned Python list with
loaded datablocks. Always pass `list(kit_names)` to keep the semantic string
inventory immutable. Reparent all thirteen objects before removing the
imported donor rig dependency. Never remove original objects by pattern.

## Reproduce and verify

Run `build.py`, `verify.py`, `render.py` sequentially with the hidden headless
Blender wrapper; run `compose.py` with bundled Python. `inspect.py` and
`components.py` preserve the source inspection used for hilt segmentation.
Scenes/reviews/private backups stay on D:, paths and hashes in receipts.
No game launch, desktop control, sprite deployment or spawning logic changes.

Independent verification reopens all ten source/candidate pairs. Original
geometry/UV/weights/normals, rig rest/pose, world transforms, parent/visibility,
team attributes, shader graphs and packed maps must be exact. Kit meshes,
curves, matrices and parents must match approved R40. Allow only copied trim
shader bindings and the hilt FACE attribute. Check shader links, actual trim
palette, native physical maps and disconnected hilt region independently.
This inherits R40 static collision checks because geometry/placement is exact;
future animations need their own clearance review.

Imported kit materials can gain a numeric suffix when their names already
exist in a finish. Verification compares all original node settings/links
and packed image hashes, allowing namespace aliases only on imported kit.
Non-node bowstring diffuse settings are checked too; original finish shader
names and their graphs must remain exact.

Actual native bow appears only through private source injection at render
time; the saved kit retains its procedural proxy and source references.
Preserve R38/shared recurve source provenance and do not embed the downloaded
native bow in these saved scenes or archives.
Reload the recurve helper after every `open_mainfile`: its native mesh cache
holds Blender datablock references which become invalid when another scene
opens. Restore private source paths after reloading, before injecting.

All ten final source/candidate pairs passed independent reopened preservation
checks, including the hidden original sabre and imported kit material aliases.
Only the visible hilt has the new region attribute. Scenes remain offline
art candidates; author trim review and future animation export are separate.
