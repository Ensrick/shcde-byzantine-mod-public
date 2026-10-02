# Sentinel R18 — smooth, thicker dark-brown shoulder strap

Author correction: "the over the shoulder belt looks a bit warped too, make
it smooth thicker and darker brown". The R17 quiver received "Much improved";
that favorable feedback is retained separately from this strap revision.
**R18 is pending author review.** No whole-unit or shooting approval is inferred.

The diagonal quiver strap has a smoothed centerline and surface-normal field,
broader 32 mm width (R17: 25 mm), 6 mm depth (R17: 3 mm), 1.2 mm beveled edges,
and dark-brown leather. Complete cross-sections share smoothly varying
torso/pelvis weights. Its two quiver-end centerline anchors remain fixed.
The original oval quiver, body, armor, waist belt/buckle and all shooting poses
are retained. This is fitted procedural geometry, not native cloth simulation.

- `out/strap_comparison.png`: matched front chest/shoulder proof.
- `out/strap_back_comparison.png`: matched back proof.
- `out/before_after.png`: whole-figure comparison.
- `out/turnaround.png`: chest-calibrated front, three-quarter, side and back.
- `out/native_comparison.png`: actual sprite camera, 1x and 4x nearest.
- `out/all_phases.png`: all 17 actual close shooting poses.
- `sentinel_strap_shoot_close_r18.gif` / `.mp4`: equipped close shooting loop.
- `sentinel_strap_shoot_game_r18.gif` / `.mp4`: sprite-camera loop enlarged 4x.

## Source, preservation and coverage

Source: `review/quiver_r17/Sentinel_Oval_Quiver_R17.blend`, SHA-256
`8fe41722fc46421a2435f238bbe4230a9fe6cd0574a017e33711f4bf0ccf54cf`.
The current R17 geometry is an immutable preservation checkpoint; it is not
a model-quality benchmark. No human-authored strap donor is claimed. The
narrow experiment is fitted over the retained human-authored base anatomy.
`contract.json` records the initial allowed/protected scope and proposed
controls; `manifest.json` records final review state.

The source selection is nonempty: 452 vertices, 450 faces, armature parenting
and one Armature modifier. It differs from the older R16 strap inventory
because the R17 mount changes the path length. The fitted strap has 904
vertices and 898 faces, closed/manifold with zero boundary edges. New UVs
cover the band and caps deliberately. The two rest centerline anchors have
zero displacement. The complete source scene's mesh/UV/weights/face material
indices/mount fingerprints, rest skeleton and saved actions are preserved;
the only added clean mesh is the procedural strap. In the dressed assembly,
all non-strap mesh fingerprints are also identical to the R17 baseline.

R17's three fitted retrieval poses are cached once as complete world matrices
and held-prop transforms. All other poses replay the unchanged R16 cache.
The R18 replay's full pose-basis and bow/arrow/nock digests match the R17
baseline at all 17 unique level phases. Original fingers and complete arm
chains are unchanged. No action is added or edited.

Fresh-reopen checks evaluate the strap at 17 level poses and 16 intervening
half-phase samples. There are **zero nonadjacent strap self-overlap pairs**
at those 33 samples, excluding seam/neighbor triangles. Raw body, head/neck,
sleeve, back-shield and quiver-attachment triangle pairs are recorded in
`audit.json`. They are not certified penetration depths, and some unwanted
equipment/body contacts remain. The quiver connections are deliberately
joined to its surface. This is not continuous collision freedom or a claim
that the complete loadout fits. Standing, walk, run, up/down shots and the
inherited R16 bowstring/armor issue are outside this correction.

The MP4 is decoded and verified at 129 frames / 40 fps / 3.225 seconds, using
the original Archer-table cadence. The GIF rounds event boundaries to 10 ms
and totals 3.220 seconds. No timing or live-game state-transition test is added.
All seven shield-pattern approvals remain unchanged. No sprite export,
runtime edit or installation occurs.

## Reproduce and local adapter

Run headless Blender 4.4 with `--factory-startup -t 2 --python-exit-code 1
--python art/sentinel/review/strap_r18/refine.py -- <stage>`.
Use one fresh process per stage: `draft`, `build`, `before`, `after`, `audit`,
`clips`. Then run Python/Pillow `compose.py`, Blender `encode.py -- close`
and `encode.py -- game`, Blender `verify_media.py`, and Python `finalize.py`.
The clean scene contains the real procedural strap and retained R17 case.
Borrowed arrows, bow and helmet are dressed in memory only; never save the
dressed scene. The local adapter is required to reproduce the equipped preview.
Media and generated scenes stay local/ignored; recipe/evidence are versioned.

Repeatable finding: the helmet-skirt fitter includes the quiver strap among
its colliders. Replacing the strap before dressing changed the protected
helmet skirt even though all original saved meshes and action poses matched.
That trial failed the dressed preservation check. The final local adapter
temporarily removes its own saved strap on load, dresses against the R17
strap, then replaces only the strap after dressing. The fresh dressed check
now matches every non-strap mesh, including `Look2_Helmet_Skirt`. Final contact
checks still include the new strap and full selected loadout; freezing the
helmet does not establish clearance. Shared helpers are unchanged.
