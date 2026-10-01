# Shoulder armor and attached straps removed, round 4

Author, 2026-10-01: "The armor we're using, the shoulder pieces do not work,
remove them and the belts on them". R4 removes that assembly from frozen R3,
`../round3/hoplite_guard_refit_r3.blend`, SHA-256
`213c62fcc11755897e1d5debafb8f0831d3d18a2a19b8c5af9f37ff04cf7f118`.
**Requested removal implemented; revised appearance awaits author verdict.**

The original human-authored donor's material 3 contains all shoulder lames and
pauldrons, leather shoulder cover, crossed front/back shoulder straps, their
buckle and rivets: source components 107–146, 7,484 faces and 7,543 vertices.
These were highlighted in atlas front/back views and inspected before removal.
Original source provenance/inventory and license-recovery status stay in the
parent folder. R3's torso is a preservation checkpoint, not a quality benchmark.

Material 5 stays: 60,360 faces / 60,362 vertices of lamellar torso and waist belt.
Saved-file audit verifies every retained coordinate, source face/vertex ID,
topology, UV layer, material graph/packed texture and skin weight against R3.
There is no additional resizing, weight change or waist-belt removal.

The earlier armor fitting had cut away 452 underlying original shirt faces.
Without armor those cuts exposed jagged seams. Restore the actual original
upper shirt from `Male_Peasant_Body` material 1, with original coordinates, UVs
and bone weights and the existing brown underlayer material: 2,167 faces and
1,465 vertices. The original skirt remains separately masked on its unchanged
source object. No new shirt shape, color or replacement shoulder armor is added.

Rig pose, local fingers, head/beard, approved convex helmet and shortened mail,
arms, original skirt, R3 corrected wrist, shield/spear mounts and action files
are preserved. Both approved gaits retain their timing and all other channels.

`shield_check.json` covers 65 discrete poses: 16 run and walk phases plus cyclic
halfway samples, and rest 20 with its keyed shield transform. Shield board versus
retained armor: **zero triangle intersections** in all samples (R3 run maximum
114 and walk 172). Shield leather-band/armor contacts remain: run maximum 709,
walk 766, rest 0. Shield-board/cloth contacts remain: run 21, walk 39, rest 0.
Rivets have zero sampled armor contacts. These diagnostics do not establish
continuous clearance or fit on every remaining animation; full fit remains open.

Headless Blender 4.4, two threads, BelowNormal. Open R3 with `build.py`; reopen
R4 with `audit.py` then `shield_check.py`. `render.ps1` makes static fitting and
equipped views plus an equipped 16-phase run and game-camera loop. `package.py`
verifies hashes, applies actual team tint, reads back each encoded GIF and
checks 900 ms total duration. Review is `../../review/medieval_guard_round4_2026-10-01/`.
Close unshielded views are labeled diagnostics; equipped media includes the shield.
No full atlas, game launch or installation.
