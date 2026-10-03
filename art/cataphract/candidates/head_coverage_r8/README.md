# Cataphract poll, cheek and throat armor R8

The author accepted R7's rear-only gap enlargement, then requested horse armor
between the ears, on both sides of the head and on the front of the neck. This
is a separate static 3D review. Source scene/hash and protected regions are in
`contract.json`; the approved 241.040 mm R7 body gap remains exactly unchanged.

## Geometry and materials

The existing human-authored Kenchoo horse supplies the anatomical fitting surface.
The horse faces -Y; the named Head bone's local Y follows the face toward the
muzzle. Its local X/Z plane defines the face cross-sections. Actual eye centers
and source head/neck components are recorded in `probe.json`.

`Cataphract_R8_Poll_Cheek_Face_Armor` replaces the shorter face guard in this
candidate. Forty-nine axial rows and 73 angular samples cover a narrow poll
between the ear roots, widening over the brow and cheeks. Explicit eye openings
remain, and the shell ends ahead of the nostrils/mouth. Required fitting rays
must hit the identified head anatomy. Ear tips are excluded from the fitting
tree. Source triangle-interpolated horse skin weights bind the new surface;
its radial clearance is 18 mm, with a 5 mm Solidify shell. It does not use a
nearest-surface Shrinkwrap that can pull the guard onto the ears.

`Cataphract_R8_Fitted_Throat_Neck_Armor` copies the original neck's 27-by-49
backing, original coordinates, UVs, weights and fitting stack. It restores
missing throat faces from the stored grid, with a fixed anatomical seam below
the new cheek guard. The rear neck surface remains unchanged. Both original
pieces are retained hidden in the new scene.

The two new pieces reuse the original R4 Varangian lamellar shaders/maps. New
head UV arc lengths preserve the source plate scale across the narrow poll;
normalizing each row to full U width compressed too many plates into that area.
No original shader graph, UV, horse skin, rider joint, saddle or blanket changes.

The [Met shaffron 2008.197](https://www.metmuseum.org/art/collection/search/35635)
provides a human-authored comparison for poll-to-nose coverage and open eyes.
It is a 17th-century Indian object, not proof of this game's Byzantine design.
No museum image or downloaded gear mesh is included. The original horse and
Nordwar material licences/provenance remain those recorded for R4/R7.

## Reproduce

Run from the repository root with Blender 4.4 and Python/Pillow:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/rear_trim_r7/_work/cataphract_rear_edge_trim_r7.blend -Script art/cataphract/candidates/head_coverage_r8/build.py -Tag cat_head_r8_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/head_coverage_r8/_work/cataphract_poll_cheek_throat_r8.blend -Script art/cataphract/candidates/head_coverage_r8/verify.py -Tag cat_head_r8_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/head_coverage_r8/_work/cataphract_poll_cheek_throat_r8.blend -Script art/cataphract/candidates/head_coverage_r8/render.py -Tag cat_head_r8_render
python art/cataphract/candidates/head_coverage_r8/compose.py
```

All Blender jobs are hidden/background, two threads, BelowNormal. Review cameras
and production `hoplite-b` lights match between source and candidate. Private
saved scenes and individual frames are ignored; this does not export sprites.

## Checks and limits

Fresh saved checks preserve all 62 original meshes, rigs, materials and assignments.
Twenty-seven unchanged visible meshes have zero coordinate drift. Each new
surface is connected. Used selections contain 812 poll, 812 cheek, 88 eye-edge
and 287 restored-throat vertices. Head/neck and horse/eye contacts are zero;
the 12 eye sightline rays are clear. The 1,232 checked rear neck surface samples
have zero drift against the actively evaluated original.

The source neck already has **770 triangle-pair contacts with the saddle blanket**;
the new neck retains exactly those counts and the original rear surface. These
and previously recorded seat/rider contacts remain outside this correction.
The cloak collider still needs updating before a later rebake. Only one mounted
rest is checked, not head/neck motion, gaits, combat, deaths or cloth. Author
verdict pending; no game installation.

## Process lessons from rejected probes

The first reconstructed head/neck shell was rejected: its generic Shrinkwrap
grabbed the ears, and the cheek and neck sheets crossed at the jaw. The new
head fits only verified face anatomy and retains a fixed opening for each eye.
The jaw/throat ownership boundary is defined in Head space, not by discarding
faces after a failing animation frame. The initial private scene and contact
receipt are retained as rejected evidence, not a production option.

**Evaluate visible source geometry for baseline contacts.** In Blender 4.4,
global `hide_viewport=True` skipped the old checkpoint's modifiers: the hidden
neck returned 2,024 triangles and 438 blanket pairs, while the actively visible
source returned 16,976 triangles and 770 pairs. Comparing the hidden backing to
an active modified candidate falsely reported a regression. `verify.py` reopens
the real visible R7 source for baseline contact and rear-surface comparison.
`contact_diagnostic.json` records this local observation. Hidden mesh data still
serve as preservation checkpoints, not as evaluated collision references.
