# Sentinel R17 — smaller oval quiver and diagonal strap

Author request: “The belt and quiver need to be refined. The quiver is too big.
Make it have an ovular opening.” This candidate is **pending author review**.
The optional belt clarification received no answer, so this pass interprets
“belt” as the diagonal quiver strap. The waist belt and buckle are preserved.

The case is flattened to a 9 × 5.8 cm section, retains its 42 cm length, and
has a genuinely hollow 8.4 × 5.2 cm oval opening with a rolled leather lip.
It tapers toward the foot and sits closer to the hip. The diagonal strap is
25 mm wide rather than 35 mm, 3 mm thick rather than 4 mm, and matches the
brown case. Complete strap cross-sections share torso/pelvis weights, with
the lower tails following the pelvis rather than different legs or arms.

- `out/before_after.png`: matched three-quarter whole figure.
- `out/case_comparison.png`: case and strap comparison.
- `out/oval_mouth_comparison.png`: unobstructed opening comparison.
- `out/turnaround.png`: front, three-quarter, side and back retrieval pose.
- `out/all_phases.png`: every unique level-shooting phase.
- `sentinel_quiver_shoot_close_r17.gif` / `.mp4`: updated level-shot preview.
- `sentinel_quiver_shoot_game_r17.gif` / `.mp4`: native sprite camera enlarged 4×.

## Preservation and actual checks

The immutable accepted shield-pattern scene is
`shield_patterns_r15/diamond_ring/Sentinel_diamond_ring_R15.blend`, SHA-256
`407f55fb2f3dbfba910de23b39e1f896afb09f25b394c9db7b43b07123df4d0e`.
The clean candidate is `Sentinel_Oval_Quiver_R17.blend`, SHA-256
`8fe41722fc46421a2435f238bbe4230a9fe6cd0574a017e33711f4bf0ccf54cf`.
The exact allowed and protected changes are in `contract.json`.

Fresh reopening verifies the rest rig, saved actions and all non-quiver mesh,
UV, weight, material and attachment fingerprints against the source. The case
has 338 vertices, 384 faces, no boundary edges, and a center ray reaches the
inner floor rather than a top cap. Three stored arrows are translated as
whole 138-vertex blocks. Their dimensions, individual shape, faces, materials
and human-model UVs are preserved against formidabelt's prepared recurve-bow
model; maximum vertex-vector error is 0.000031 mm. Stored arrow/case triangle
pairs are zero. These are shape/contact checks, not historical reconstruction.

The original R16 pose cache is unchanged. Only right upper arm, forearm and
hand in draw 1, draw 2 and release 8 are fitted to the new mount; the drawn
arrow in draw 2 follows that hand as a rigid object. Original finger-local
poses, body, legs, head, left arm and all other phases are retained, with
maximum protected matrix-entry error 0.0000003. Measured local wrist bends
are 19.1°, 3.9° and 12.1° respectively, reduced from the old retrieval bends.
Targets lie within 0.001 mm of the right grip. Numerical fit is not approval
or a complete anatomical certification. Earlier inward/vertical mount trials
that increased wrist bending were rejected; `mount_probe.json` records probes.

All 17 level poses were rendered in close and game cameras and inspected in
the full phase sheet. At those poses the case has no triangle pairs against
the selected body or shield surfaces, except the strap's mounted connection
(74 raw case/strap pairs). Raw strap/body triangle pairs remain and are
recorded in `audit.json`; intended surface contacts and penetration depth are
not classified. Strap clearance is **not certified**. There are no continuous,
half-phase, standing, walking, running, or up/down-shooting checks in this pass.
The inherited R16 bowstring/armor intersections remain unresolved.

The MP4 uses the local Archer-table cadence: 129 update frames at 40 fps,
3.225 seconds. Blender's decoder confirms the actual frames, dimensions and
frame rate. GIF event boundaries round to 10 ms, totaling 3.220 seconds.
No live-game test, sprite export, runtime change or installation was performed.
All seven shield-pattern approvals remain scoped and unchanged; this diamond
sample does not select a permanent default or establish animation approval.

## Reproduce and local adapter requirement

Run headless Blender 4.4 with `--factory-startup -t 2 --python-exit-code 1
--python art/sentinel/review/quiver_r17/refine.py -- <stage>`.
Use a fresh Blender process for each stage: `inspect`, `build`, `before`,
`after`, `mouth_before`, `mouth_after`, `clips`, `audit`. `probe_fit` is
diagnostic only. Run `compose.py` with Python/Pillow, then Blender
`encode.py -- close`, `encode.py -- game`, `verify_media.py`, and finally
Python `finalize.py`. Rendered media and the generated scene stay local/ignored;
the recipe and evidence records are versioned.

The saved scene contains the clean case and recipe metadata. Strap fitting,
borrowed arrows, helmet and bow, and dependent retrieval poses are applied
by the local adapter in memory. Never save the dressed review scene. Merely
opening the clean scene without this adapter does not reproduce the preview.

Repeatable lesson: B3 calls `sentinel_gear.dress()` a second time, restoring
the original capped quiver and arrows after the first slimming pass; cached
`hip_quiver.install()` then skips that pass. The local adapter rebuilds the
case after the second dress and repacks whole arrows. Shared helpers remain
unchanged. A vertex-by-vertex nearest-column arrow assignment was avoided
because it can deform disconnected arrow parts. The empty-centre exclusion
helper failed during a strap audit, so the local audit uses separate evaluated
BVHs with no grip-exclusion list. Raw contacts are reported, not called passes.
