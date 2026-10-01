# Original Hoplite torso restored - 2026-10-01

Author: "Yeah, go back to the previous torso we were using". Restore the original
quilted cuirass, tunic/coat, belt/buckle and slit liner from the approved front-bib
removal checkpoint (`../collar_removal_candidate/hoplite_no_throat_bib.blend`,
`5a15b75`). The rejected donor checkpoints remain frozen as history.

The build starts from R4 and removes its two remaining donor outfit objects:
60,360 torso/belt faces and 2,167 donor-fit underlayer faces. Reveal the original
cuirass, body, buckle and slit liner; remove only the added original-skirt-only
mask and its vertex group. Restored parts total 3,956 vertices / 4,568 faces.
No geometry, material or skin-weight redesign is involved.

The saved-scene audit independently compares all four restored objects with the
pre-donor source: coordinates, topology, face materials, every UV layer, named
weights, shader graphs/packed images, transforms, modifier settings and visibility.
Other-object and pose fingerprints match R4 exactly. Approved convex crown, beard,
R2 shortened lower helmet mail, arms/fingers, shield/spear mounts and the R3 carry
wrist correction remain. Front bib stays absent. All source action hashes match;
approved walk/run timing remains intact and relaxed-rest keyed fingers stay intact.

Review `../review/torso_restored_2026-10-01/` shows a matched four-angle comparison
and turnaround (shield hidden only for diagnostics), plus a full equipped 16-phase
900 ms run from the close and game cameras. Encoded GIF frames are read back into
all-phase sheets. Cycles, actual atlas lighting, team tint and sleeve/helmet recipes.
This verifies restoration and provides appearance review; it does not establish
clearance on every action. Existing motion greenlights are retained.

Headless Blender 4.4, two threads, BelowNormal. Open frozen R4 with `build.py`,
reopen the candidate with `audit.py`, run `render.ps1` modes fit/run/game and
`package.py`. SHA receipts name all source scenes, actions and review inputs.
No full sprite atlas, game launch or install.
