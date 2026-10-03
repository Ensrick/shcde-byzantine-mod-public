# Cataphract front/hind horse armor with an open saddle area

The author requested a gap through the middle saddle portion, keeping front and
hind armor. This R5 review builds directly from the saved R4 Varangian-pattern
candidate. Exact source path/hash and permitted edits are in `contract.json`.

## Identified region and implementation

The horse faces **-Y**, with +Z upward. `probe.py` measures the actual `BR_Tack`
connected pieces rather than trusting the old R3 top-hole bounds. The existing
saddle blanket runs from **Y -0.59 to +0.03 m**, while its seat is shorter. The
chosen opening extends slightly past the blanket to **-0.62 to +0.06 m**.
This clears the middle armor through its full height and width, not just the seat.
The original human-authored horse and its existing saddle remain the references
for the region; no historical fit or equipment claim is inferred from our model.

`split.make_section()` duplicates the original full body shell into separate
front-quarter and hind-quarter objects, retaining every source vertex, face,
UV, original group weight, material and inherited armature/fitting/thickness
modifier. A new fixed keep group and a MASK modifier **before** the armature
retain the front or hind geometry. Both masks are anatomical rest-space choices,
independent of frame, action, collision or camera. The original complete shell
is kept hidden and recoverable. No horse skin is deleted to make the gap look open.

The front body piece joins the already existing neck/chest protection; the head
and neck defenses are unchanged. The hind piece retains the croup, rear curtain
and tail parting. The original UVs keep the R4 lamellar texture phase and scale.
Mask selection follows the original grid, so the final edges differ slightly from
the proposed cutting planes. The measured rendered-body gap is **698.2 mm**.

Selected base regions are nonempty: **326 vertices / 246 complete retained faces**
in front and **1,456 vertices / 1,238 retained faces** behind. Unused control
vertices are not counted as visible coverage. Checks and framing use actual
evaluated triangles and their used vertices.

## Saved checks and limits

The reopened proof verifies all **50 original meshes**, original UVs/weights,
joint poses/binds, attachments, modifiers and material assignments. Original
visibility changes only for the explicitly replaced complete body shell.
Every other visible mesh compares with **zero evaluated coordinate drift**.
New sections preserve source coordinates, topology, UVs and original weights
exactly underneath their fixed masks.

The two visible sections contain 2,102 / 10,324 used evaluated vertices and
4,200 / 20,640 triangles. The complete saddle blanket's longitudinal bounds lie
inside their opening. At the saved mounted rest, exact triangle-pair overlap
counts are zero against the horse skin, saddle/tack, rider torso, bracers/greaves,
gloved hands and the existing native cloak. These are static local measurements,
not continuous motion or anatomy approval.

The old cloak bake is unchanged. Its old horse/barding/saddle collision proxy
still represents the earlier complete shell; **update that proxy to the new
visible sections before a future native cloak bake**. The former full shell must
not silently remain the collider for the new equipment design. Gaits, attacks,
deaths and new cloak dynamics are not tested in this pass.

## Reproduce

From the repository root, with Blender 4.4, headless and one job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_barding_r4/_work/cataphract_varangian_horse_lamellar_r4.blend -Script art/cataphract/candidates/saddle_gap_r5/build.py -Tag cat_saddle_gap_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_gap_r5/_work/cataphract_front_hind_saddle_gap_r5.blend -Script art/cataphract/candidates/saddle_gap_r5/verify.py -Tag cat_saddle_gap_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_gap_r5/_work/cataphract_front_hind_saddle_gap_r5.blend -Script art/cataphract/candidates/saddle_gap_r5/render.py -Tag cat_saddle_gap_render
python art/cataphract/candidates/saddle_gap_r5/compose.py
```

Wait for each command to complete before its dependent step. The local saved
source/private blends are required, as in R4. The opening is reviewable from a
matched side and overhead pair with the rider temporarily hidden. Front/rear
views show retained protection, and a complete mounted view retains the rider.
All use Cycles with original PBR maps and production `hoplite-b` lights. The
renderer keeps fixed cameras between before/after and never saves either scene.

Repeatable lesson: derive an equipment opening from actual saddle/blanket parts,
not a historical top-hole constant. Treat a full-width equipment gap separately
from a small seat opening. Keep intended topology/visibility edits explicit, and
check used evaluated geometry and dependent collision proxies.

Source provenance is unchanged: existing Kenchoo horse geometry (CC BY-NC-SA),
Quaternius motion (CC0), Nordwar original lamellar maps (CC BY 4.0), and the
existing rider/gear sources in `CREDITS.md`. R4 contains the texture crop receipt
and Nordwar attribution. This pass introduces no downloaded asset.

Author review is pending. No atlas, runtime or game files are changed.
