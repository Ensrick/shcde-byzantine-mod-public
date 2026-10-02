# Cataphract full barding — R3 fitting candidate

The author requested armor around the entire rear, parted at the tail, plus
neck and head protection that follows the horse's geometry. R2 (`3f0e9f0`)
was a preservation checkpoint; its skirt ended too far forward and its head
plate did not cover the neck or cheeks. R3 is a separate candidate, not an
approved or installed replacement.

## Scope and anatomy

Only new horse-armor geometry is built. The original horse, rider, hands, rig,
gear, source materials and twelve complete rider idle poses are protected.
Production files, atlases and game files remain unchanged.

`fitted_armor.py` starts with the human-authored horse surface in
`unit_cataphract_kenchoo.py` / `outfit_cataphract.blend`. The original Kenchoo
geometry is CC BY-NC-SA, while the Quaternius motion is CC0; see
`art/cataphract/b3/KENCHOO_CANDIDATE.md`. The misleading `CC0` in a local
object name does not change the geometry's license. No new donor is used.

The source horse faces -Y, +Z is up and X separates its sides. Actual surface
components are identified from connectivity and bounds, then their nonempty
counts are recorded. The tail is a 382-vertex component weighted to `Back`;
the nominal `Tail` bones do not identify its vertices. The neck is the
413-vertex component spanning Y -1.067 to -.352 and Z .932 to 1.777.

The shell samples outward rays from the horse's own contours. Rump/flank
armor includes the upper haunches and a continuous lower curtain, with a
narrow rear split beside the actual tail. Its free lower edge surrounds the
projected body/upper-leg envelope, rather than pinching around one horizontal
cross-section. The saddle opening and neck join are explicit boundaries.
The neck/chest join is identified separately from the legs and tail. The
collar ends behind the jaw instead of draping under the muzzle. The face mask
uses the actual Head frame, wraps over the brow/nose/cheeks and leaves the
eye and ear regions open. The original geometry is not deleted or repainted.

All pieces have named anatomical regions, triangle-interpolated source-horse armature weights,
UVs, lamellar shader relief and a 5 mm backing thickness. Source normals
include internal/flipped faces. Body/head fitting clearance follows the
verified outward ray. The neck uses outward-corrected hit normals; both the
neck and upper body are densified and fitted after skinning to the existing
outward-normal horse proxy. Lower skirt fitting remains a loose drape.
Body clearance is 32 mm, neck 20 mm, face 16 mm. These are geometry-fitting
operations, not native cloth output or changes to the horse underneath.

## Local failures and corrections

The first full-coverage fit cut into the hind thighs because it copied one
horizontal cross-section. The projected body/upper-leg envelope corrected
that. Restricting the neck to its isolated source component caused legitimate
rays to miss at the open chest/head joins; those adjacent surfaces are now
included, with an explicit collar boundary behind the jaw. Nearest-four-vertex
weight transfer was replaced with barycentric weights from the hit triangle.
Sparse fitted faces still crossed a skin crease despite their vertices being
clear. Simple subdivision plus evaluated fitting corrected these contacts;
no frame-dependent contact mask or original-source deletion is used.

## Reproduce locally

From the repository root, with Blender 4.4 installed:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/outfits/outfit_cataphract.blend `
  -Script art/cataphract/candidates/barding_r3/render.py `
  -Tag cat_barding_r3
```

Add `-ScriptArgs '--fit-only'` to check four complaint-focused views before
rendering the complete turnaround and idle. The runner is headless, hidden,
two-threaded and BelowNormal priority. It does not open Blender or the game.
The unit reuses a private copy of the exact R1 rider cloak idle cache when
its fingerprint matches. All protected inputs are frozen and rechecked.

Compose the PNGs using the repository's Python/Pillow environment:

```powershell
python art/cataphract/candidates/barding_r3/compose.py
```

Use `contact_probe.py` on the saved proof to locate actual intersecting
triangles. `probe.py` and `inspect_parts.py` are anatomy diagnostics; no source
meshes are changed by them. Large working blends and raw frame PNGs are
local under ignored `_work/` and `frames/`. Shareable sheets, receipt and
check reports live in `art/cataphract/review/barding_r3/`.

## Review and limits

This is the full-coverage **fitting pass**. R3 follows the source horse's skin;
it has not inherited R2's shorter skirt cloth bake. A new native cloth bake
and gait/attack/death coverage require this fit to be accepted first. No
claims about other actions follow from the twelve source idle samples.
`attachment_checks.json` records actual evaluated contacts and protected
geometry; `saved_proof_checks.json` verifies the reopened scene. Numbers
are local measurements, not an author verdict. Author review is pending.

The final fitting run (`cat_barding_r3_final`) measured zero triangle-pair
intersections against the horse, rider legs, cape, shield and eyes in all 12
mace idle samples, with zero rider pose drift. All 21 protected source mesh
position hashes match, including in the reopened proof. Used body/neck/head
surfaces each form one connected component (3,258 / 1,111 / 1,355 used control
vertices). The review GIF has 12 frames at 150 ms, totaling 1.8 seconds. All
eight facings, four targeted close-ups, and idle phases 1/4/7/10 were inspected
before sharing. Full-frame subject bounds are checked; diagnostic close-ups
deliberately crop unrelated saddle/legs outside the fitting region.
