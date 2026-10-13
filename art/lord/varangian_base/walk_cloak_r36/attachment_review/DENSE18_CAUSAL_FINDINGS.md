# Dense18 clipping mechanism

The measured next trial is consistent, fixed triangulation from fitted input through Cloth and final replay, combined with the proposed finer physical topology. Leave collision margins unchanged initially. Larger clearance does not address the observed diagonal mismatch and may worsen the visible collar ledge.

The eight selected RED phases reproduce the frozen actual shell pairs exactly. Both failing quads use the first-to-third diagonal in the fitted input, but the opposite diagonal in actual saved evaluation. Testing the original diagonal on the same captured native control/shell points and actual body surfaces produces zero intersections at every selected phase. The alternate saved diagonal produces 4–18 pairs. No material boundary edge crosses: the measured crossing events involve quad diagonals and body edges inside the faces.

This is supported by Blender 4.4's implementation: Cloth initialization copies mesh tessellation into its internal triangle array, and later collision BVH updates use that stored array. Mesh runtime tessellation can be recomputed when positions change. These are primary-source facts from [Cloth implementation](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc) and [mesh tessellation documentation](https://github.com/blender/blender/blob/v4.4.0/source/blender/makesdna/DNA_meshdata_types.h). The old actual runtime Cloth triangle array was not captured, so correspondence to the fitted input is an inference rather than a retained native certificate. Explicitly validating the new input/physics/replay triangles removes that uncertainty.

All selected native base corners are outside their target volumes. Guard corner nearest distances are 7.16–9.67 mm; shoulder corner distances are 11.31–12.91 mm. Their rendered shell interiors enter the closed targets. Complete surface winding identifies inside intervals, and exact distance to the actual triangle soup bounds the maximum penetration along each intersecting rendered diagonal to 10 micrometres:

| Target | Actual phase | Diagonal maximum penetration bound, mm |
| --- | ---: | ---: |
| Guard | 256 | 0.756–0.760 |
| Guard | 257 | 0.740–0.750 |
| Guard | 330 | 0.786–0.793 |
| Guard | 343 | 0.463–0.473 |
| Shoulder | 278 | 0.015–0.023 |
| Shoulder | 285 | 0.468–0.478 |
| Shoulder | 314 | 0.513–0.521 |
| Shoulder | 317 | 0.004–0.009 |

These are bounds along the actual diagonal paths at eight selected phases, not entire-face depth maxima or a complete 121-phase depth audit. Regular face sampling also confirms interior penetration, but can miss the very narrow shoulder intervals. Nearest-normal signs near sharp corners can misclassify outside points; the closed-volume classification avoids that mistake.

The guard is closed with consistent edge orientation. Shoulder index topology has 128 seam boundary edges, but exact coincident-position welding yields a closed, consistently oriented geometric surface. Both have positive signed volume, no degenerate triangles, and positive transform determinants. Guard contact normals include both sides of its thin metal shell; the near-179-degree span represents opposite surfaces, not an inverted-normal fault. Shoulder contact normals span approximately 64.8 degrees. No open geometric surface, negative scale, or inconsistent normal orientation was found on these targets.

The frozen collider route was reconstructed in disposable memory and checked against the actual protected actor at every native integer phase 0–120, mapped to source 240–360. All 34 proxy objects match world positions and actual triangles bit for bit, and match the retimed native source objects as well. Collision follows the deformations: guard Solidify then Collision, shoulder Armature then Collision. Collision is enabled, outer thickness 3 mm, inner thickness 1 mm, culling false, normal override false. Later periodic phases 480–600 and native substeps were not separately evaluated in this diagnostic.

The single read-only Blender diagnostic exited 0 in 47.266 seconds. It performed no cloth solve, native save, or render and reopened the untouched candidate in memory before exit. No reviewer Blender remains. Full fixed-diagonal contacts at all 121 phases would require fresh actual geometry; the eight retained phase captures do not establish that broader result. The pointed nape, broad collar ledge, loop seam, and author drape review remain separate unresolved requirements.

Compact evidence is under `C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/dense18_physics_v1/`:

- `actual_proxy121_surface_hashes.json`: `464a17b1bd74dd4f0731b261417fc162382ea7f494967c8a70e0ef460f8dc813`
- `selected_geometry.npz`: `344ca5385d7489e785a51a73111a69158d2ab73ac635ccc5e559c2c953362fd3`
- `selected_patch_diagnostics.json`: `516c29ce6698727a966e7950a9d8e9bcc41a1f5942631b5c231682c8a1b2d26c`
- `DIAGONAL_COMPARISON.json`: `449b8cee1b68caca609a3a625cc5ec81ec2496e4be74402199506db51bc66fc5`
- `BOUNDED_DIAGONAL_DEPTH.json`: `26e027b22bc02a34c9858b6bd373117b3acd1f9eb26c6f225f5a5c38dcfca943`
