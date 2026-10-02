# Cataphract connected horse armor — R2

Author request, 2026-10-02: remove the appearance of separate rectangular armor
chunks, potentially using cloth/physics, and add armor on the horse's head.
**Candidate for 3D review; not approved, exported or installed.**

- [Matched front, side and three-quarter comparison](cataphract_barding_before_after_r2.jpg)
- [Compact before/after](cataphract_barding_comparison_r2.jpg)
- [All eight directions](cataphract_barding_all_angles_r2.jpg)
- [Head armor close-ups](cataphract_head_armor_r2.jpg)
- [Three-quarter idle](cataphract_barding_idle_f4_r2.gif)
- [Side idle](cataphract_barding_idle_f5_r2.gif)
- [Game-scale silhouette/material proof, 1x and 4x](cataphract_barding_native_r2.png)

## Scope and backup

R1 is preserved at commit `c680e64`, including its original eight-angle preview.
This recipe reads `art/outfits/outfit_cataphract.blend`, the existing Kenchoo
horse and pinned Cataphract common code. Production scenes, state scripts,
runtime, atlas outputs and installed game files remain untouched.

Only the horse's visible armor is changed: a new continuous U-shaped lamellar
backing replaces the twelve rigid skirt panels; the upper horse armor has a
matching small-plate material; a fitted steel forehead/nasal plate is added.
The tail opening remains. The eye areas, ears, nostrils and muzzle remain clear.
Small lamellae and their seams are shader relief on a connected backing, not
hundreds of separately simulated plates. The nasal plate has a rigid Head socket.

The rider's source geometry and complete idle joint matrices are protected,
including the original fingers. Horse geometry, tack, rider armor, shield,
weapons and cloak geometry/materials are preserved. The existing cloak's cache
is reused rather than silently making a new cape; new armor/cape intersections
are checked explicitly. This does not certify the inherited rider posture or
its unresolved 28.7 mm shield/rein-arm reach diagnostic from R1.

## Physical backing and named controls

`candidates/barding_r2/barding.py` defines `COLS`, `ROWS`, `HEM`, `FLARE`,
`CLEAR` and `SETTLE_CYCLES`, with separate `make_head`, `enable`, `bake_idle`
and `show` operations. The skirt has 1,649 vertices and 1,536 quads in one
connected open surface. It uses the horse's verified existing suspension line,
smoothed around the chest, with a free lower hem and an open tail boundary.

Native Blender 4.4 Cloth runs after the moving horse pin-target Armature and
before thickness. Two top rows are fully pinned, the third partially pinned.
The horse's corrected outward-facing collision proxy supplies contact; the
backing uses high stretch/shear/bend stiffness, damping, no wind or turbulence.
Self-collision is disabled for this restrained idle test. This is an armor
backing approximation, not a physically accurate simulation of individual
lamellar plates or evidence that all gaits will work.

A private action copy drives the pins and horse collider through repeated
source idle cycles. Ten cycles settle before recording 36 subframes at 20 fps.
Output preview samples twelve phases at 150 ms, totaling 1.8 seconds.
The source idle, source Action f-curves and rider motion are never overwritten.
The raw cloth retains 23.1 mm of endpoint drift after settling. A smooth C1
post-bake correction removes that drift over the loop, with a maximum 23.1 mm
change at the free backing and **zero change at the pinned rows**. This is
recorded separately from the physical simulation, not described as natural
convergence. The closed cache has a 7.2 mm maximum subframe step and edge-length
ratios 0.935–1.143 relative to the constructed rest mesh. The upper ratio is a
remaining deformation limit to examine visually; this is not rigid-plate physics.
Cached points disable Armature/Cloth on the visible backing to avoid applying
skin deformation twice; thickness stays enabled. `_work` contains the local
NPZ, measurements and proof scene. Cache reuse checks the recipe SHA and unit
source fingerprint.

## Verification and known limits

`attachment_checks.json` records actual surface-triangle intersection counts
at twelve output phases against horse, rider legs, cape and shield, plus the
head armor against the horse. Source geometry hashes and full rider pose
matrices must match exactly. This is sampled coverage, not a continuous
collision guarantee. Resting-idle fitting is the scope: walk, gallop, attacks,
celebration and death armor deformation remain untested and must be reviewed
before a complete unit export. The lance family has a static fit preview; it
does not yet have its own cloth motion/contact coverage.

Current twelve-phase checks detect **zero** surface intersections for each
listed collider; all protected source geometry hashes and rider matrices match.
Those figures apply to the closed cache, after the loop correction. Steel armor
on a bay horse is shown; four-coat and gold-armor recipe integration is still
pending. Those production variants are not changed by this private preview.

`manifest.json` records source hashes and measured physics. The frame-edge,
nonempty-image and GIF checks in `compose.py` concern delivery only. They are
not author approval or evidence of natural anatomy. Rendering uses Cycles,
the sprite config's lights and actual red team tint, with eight samples.

The first physics probe was rejected because every recorded frame was identical.
Toggling thickness visibility inside the simulation loop invalidated Cloth's
state. The corrected recipe disables thickness once for the full sequential
bake, then restores it. An early head fit also rejected missed ray targets:
dominant Head weights alone cut artificial holes at the Head/Neck3 seam. The
fitting ray now queries the complete original horse surface, while its bounded
head profile and actual contacts are checked separately. These are local
diagnoses, not general guarantees of Blender behavior or anatomical quality.

## References and provenance

The human-authored Kenchoo horse supplies the head/body fitting surface, and
Quaternius supplies the source horse motion. Existing licenses and attribution
are preserved in [the Kenchoo notes](../../b3/KENCHOO_CANDIDATE.md).
No new third-party geometry is downloaded or incorporated in this round.

The Met's [Dutch shaffron, ca. 1620](https://www.metmuseum.org/art/collection/search/25124)
is a reference for forehead/nose coverage and clear eye/ear openings. It is
later European armor, **not evidence for a Byzantine period reconstruction**;
this new head plate is a simple game-art prototype, not a reproduction of that
artifact. Blender's [Cloth shape settings](https://docs.blender.org/manual/en/latest/physics/cloth/settings/shape.html)
and [physical properties](https://docs.blender.org/manual/en/latest/physics/cloth/settings/physical_properties.html)
describe the pin/stiffness concepts. Actual properties above are queried/set
against the installed 4.4 API; no newer geometry-node cloth feature is used.

## Reproduce (headless)

From repository root, using Blender 4.4 and a Python environment with Pillow:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend -Script art/cataphract/candidates/barding_r2/render.py -Tag cataphract_barding_r2
python art/cataphract/candidates/barding_r2/compose.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/barding_r2/_work/cataphract_barding_R2_PROOF.blend -Script art/cataphract/candidates/barding_r2/verify_proof.py -Tag cataphract_barding_r2_saved
```

`--fit-only` makes a static fit test; `--physics-only` makes the private cloth
cache without rendering; `--reuse-physics` renders a cache whose fingerprints
still match. Pass these via the runner's `-ScriptArgs`. The `_work` proof scene
is a local saved fitting snapshot, not an installed unit or complete animated
delivery blend.
