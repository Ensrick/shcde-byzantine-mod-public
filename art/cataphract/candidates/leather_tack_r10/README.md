# Cataphract leather tack and lower armor edging R10

The author asked for leather blinders, a team-colored head harness with reins,
and leather edging along the lower horse armor skirts matching the rider's
armor. This separate review candidate starts from the frozen R9 scene in
`contract.json`. R9 head coverage/ear holes, R8 neck armor, rider, horse, saddle
and the accepted R7 body gap remain preserved. Author verdict pending.

## Finish and provenance

All leather uses existing human-authored Nordwar rider armor maps through private
copies of `varangian_armour_torso_gold_trim`. UV remapping samples the original
1024px atlas without creating or editing a bitmap. Brown blinders/reins use the
plain leather patch at top-left pixel rectangle `(480,579,605,625)`. Hem binding
uses the original torso's lower brown edge at `(70,350,260,358)`. Corresponding
normal and roughness maps use exactly the same region; metallic is disconnected
and set to zero on the new leather materials. Original shaders/images stay intact.
Existing Nordwar and Kenchoo provenance/licences remain those recorded for R4/R8;
no newly downloaded asset or generated bitmap is added.

The head harness uses that same leather grain. Its albedo luminance modulates
the native-style RGB team tint, keeping the surface texture. A named
`R10_Team_Tint` RGB node and `team_colour`/`equipment_region` metadata identify
the bridle as the new team region. Blinders, reins and hem remain fixed brown.
The red/blue and emission-ID renders show the actual material assignments in 3D.
These are export inputs, not a claim that production atlas routing is installed.

## Geometry and native bindings

The existing human-authored Kenchoo skull and the saved R9 head/R8 neck armor
supply the fitting surface. Crown, brow, nose and two cheek straps are sampled
in the actual Head frame, with nine samples across their widths. Semantic
vertex groups identify all five regions. A nearby radial envelope bridges armor
openings and layered rims; following each ray directly onto skin made the straps
cut through the metal as they crossed an opening. The envelope samples axial
offsets +/-12mm and angular offsets +/-0.12rad, adding 11mm outer clearance.
This preserves the underlying armor instead of changing it to fit the harness.

Head straps bind natively to the Horse Head bone. Copied blinders retain R9's
exact geometry, UVs, weights and modifiers while changing only their material.
The original blinders and reins remain hidden checkpoints in this candidate.

The two curved slack reins connect the nose/cheek junctions to the actual front
pommel surface. They stay outside the neck/body armor and out of the rider's
hands. Their endpoints are sampled from actual geometry, not arbitrary floating
coordinates. A saved native Surface Deform binding follows the horse surface;
complete gait behavior and end-anchor behavior during head motion need review.

Leather edging follows actual lower boundary edges of the front/hind barding:
52 front edges and 160 hind edges. The 27mm strip extends 3mm below the edge and
24mm into the existing surface, with a 2mm leather thickness. Its 9mm surface
offset clears the original solid steel shell. Native Surface Deform bindings
target each original armor piece. Original armor topology, UVs and weights are
unchanged. The rear split remains visible between the two hind hem paths.

## Reproduce

Run sequentially from the repository root using Blender 4.4 and Python/Pillow:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/poll_blinders_r9/_work/cataphract_poll_blinders_r9.blend -Script art/cataphract/candidates/leather_tack_r10/build.py -Tag cat_tack_r10_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/leather_tack_r10/_work/cataphract_leather_tack_r10.blend -Script art/cataphract/candidates/leather_tack_r10/verify.py -Tag cat_tack_r10_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/leather_tack_r10/_work/cataphract_leather_tack_r10.blend -Script art/cataphract/candidates/leather_tack_r10/render.py -Tag cat_tack_r10_render
python art/cataphract/candidates/leather_tack_r10/compose.py
```

The runner uses hidden background Blender, two threads and BelowNormal priority.
Saved scenes and individual frames are retained locally in ignored `_work/`
and `frames/`. All review renders use Cycles and production `hoplite-b` lights.
Source/candidate comparisons share cameras. The blue proof changes only the
new bridle, keeping the source outfit red. The 96px proof is a reduced review
frame, not a production game sprite.

## Checks and limits

Fresh reopening preserves all 67 source meshes, original rigs, shader graphs
and assignments. Twenty-eight unchanged visible meshes have zero evaluated
coordinate drift. The accepted R7 body gap remains 241.040mm. All six new
pieces clear the tested horse, eyeballs, head/neck/body armor and rider torso,
gloves and leg armor in the saved rest. Five bridle regions are nonempty.
The native reins and hem bindings are saved and bound. Eight facing rotations
produce a maximum local-coordinate drift of 0.000298mm on the new pieces.
This is an attachment test, not validation of gaits or cloth behavior.

Initial direct-ray straps cut through layered armor rims; fitting an outer
envelope fixed those measured rest intersections. Initial reins ended at a
floating side coordinate and touched the rider's lamellar skirt; using the
actual front pommel surface and a forward route cleared those contacts.

Author review remains pending. Head/neck motion, all gaits, combat/deaths,
cloth rebakes, inherited saddle/rider issues and production sprite integration
remain outside this round. No game launch or installation.
