# Four-B cross placement, R22

Requested 2026-10-03: raise the cross centre on both shield shapes and pull
the Bs inward to the corners of a square, clear of the tapered shield edges.

Only the 3D paint geometry is replaced. The cross intersection rises 0.115 m;
all four complete original Hoplite B glyphs retain their shape, orientation
and 0.90 uniform scale. Their bounding-box centres sit at equal +/-0.108 m
horizontal and vertical offsets. The cross is 0.050 m wide, with shortened
ends to keep paint clear of the perimeter. Its three bars are disjoint to
avoid overlapping paint at the intersection.

Both approved boards, mount, boss masks, baked-shadow repairs, worn materials,
packed images and the complete rider/horse assembly are preserved. Paint is
projected onto the existing front triangles with barycentric UV and custom
normal interpolation; it follows the curved face with a 0.3 mm offset. The
gold is fixed paint, not a team-coloured or polished metal surface.

## Reproduce

Use headless Blender through `art/varangian/gear/run_blender.ps1`, one job at a
time, from the repository root. Run these Python scripts in order:

1. `art/cataphract/candidates/shield_cross_center_r22/build.py`
2. `art/cataphract/candidates/shield_cross_center_r22/render.py`
3. `art/cataphract/candidates/shield_cross_center_r22/finalize.py`

Run `compose.py` with the bundled Python/Pillow to assemble the actual Cycles
renders. It does no art editing. Use the exact R20 cross and R21 almond-cross
scenes identified by SHA256 in `manifest.json`; these source scenes remain
unchanged. If missing, follow the rebuild chain in `../../shields/README.md`.

`saved_checks.json` records original-object preservation before saving,
saved-scene gear hashes, square glyph centres, boss masking, and custom-normal
quantization error. `package_update_checks.json` verifies only the two cross
libraries changed and all twelve isolated libraries still load correctly.
These are static gear checks, not complete-action or in-game acceptance.

## Review

- `cross_before_after_r22.jpg`: same camera and palette, previous/new per shape.
- `cross_both_shapes_r22.jpg`: new design on both shields, red and blue teams.

Pending author review. No sprites exported, runtime changes or game deployment.
All source credits and release restrictions remain in `../../shields/README.md`.
