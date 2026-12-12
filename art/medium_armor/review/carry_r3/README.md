# R3 — flatter and shinier carried lamellar

**Latest verdict, 2026-10-02:** author approved this static look with
"Excellent! Now let's do the in-armory appearance on the rack." This supersedes
the pending-review status recorded below when R3 was first delivered. Approval
covers the shown shape, material and front arm fit; the full walk is unfinished.

Author accepted the general R2 look, asking for shinier metal, slight flattening,
and a correction to direction 3 where the arm appeared to pass through the armor.
This is a bounded carry-only revision; the workbench, worn armor and R2 files
remain unchanged. The shoulder additions and sideways orientation are retained.

## Edit contract

Baseline: `local_blends/medium_chest_shoulders_r2.blend`, SHA-256 recorded in
`carry_r3_receipt.json`. Human-authored asset remains Nordwar's Viking lamellar
armor, CC BY 4.0. Allowed changes: carried depth, steel material, front-view
prop placement and foreground mask. Protected: native worker pose/pixels,
chest/shoulder mesh topology and UVs, source textures, all source blend files.

The three named meshes contain 994 vertices / 1,691 faces. A new intermediate
parent scales original garment Y to 0.70 about the established garment center;
X and Z remain 1. This reduces the carried empty shell's depth by 30%, while
preserving its length and shoulder width. It does not change any worn outfit.
This numerical amount is an implementation choice for review, not a previously
approved user specification. The underlying vertex/UV data is untouched.

Local material copies use the existing metallic map to brighten only steel
albedo by 1.50 in linear space. Metallic multiplier changes 0.60 to 0.68 and
steel roughness 0.45 to 0.34. Leather base color, source maps and normal map are
unchanged. Camera and native-v7 lighting are identical to R2. Matched old/new
material views use identical flattened geometry, with front and side coverage.

Direction 3 prop center moves from (64,65) to (58,65) in the established native
pivot canvas. The corrected native foreground mask includes the full forearm
and hand, which the R2 mask truncated near its end. Native pixels are retained;
the wrist/fingers are not repainted or reposed. The narrower prop now seats
inside the outer hand/forearm silhouette. Its exposed former shield rim is
removed. Other direction centers and native foreground masks remain unchanged.

## Review and actual coverage

- `build_carry_r3.py`: saved scene, 8 detail and 8 native-size direction renders,
  plus 4 matched old-material comparison renders.
- `preview_carry_r3.py`: all-eight-facing static phase-0 composites, before/after
  front and side, native-size/4x strip, isolated eight-view GIF. Local native
  art is in ignored `_native/carry_r3/index.html`.
- `verify_carry_r3.py`: fresh saved blend load; all three mesh/UV digests match
  R2 and the baseline file digest is unchanged. Parent scales and shader values
  verified from the saved candidate.
- All eight composite and isolated views, material comparison and native strip
  visually inspected. Alpha bounds remain within each 64px prop canvas. Eight
  GIF views decode. Per-direction opaque/near-white counts are recorded in
  `carry_r3_validation.json`.

At identical flattened geometry, native front/side average opaque RGB rises
from 47.87/61.82 to 52.68/67.37; 95th-percentile brightness rises from 96.72/111.60
to 110.18/128.40. These are local readability measurements, not a quality verdict.

R3 author review pending. Static fit only: full walk masks/motion, original
shield ground-shadow replacement and production team/cutaway masks remain.
There is no 3D worker in this scene, so no geometric arm-collision result is
claimed. No runtime, atlas or installed game file changes.
