# Icon Bearer: approved Varangian horizontal cut adaptation

Author request: "I want to see if you can use the Varangian's sword swing".
This is a separate proposed 3D action. Nothing is exported or installed here.
The previously approved Icon R82 cut, R94 thrust and installed R11 cheer remain
preserved. Current action approval is separate from approval of this candidate.

Use the Varangian **R7 horizontal sword cut**, author-approved October 7
("Excellent! Next?"). Its complete scene is
`art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend`,
SHA256 `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520`.
The corresponding body checkpoint is hashed in `body_receipt.json`.
Its inherited human source is Quaternius CC0 UAL2 `Sword_Regular_A` and
`Sword_Regular_A_Rec`, through the approved Icon R82 and Varangian R7 revisions.
Original source GLB SHA256
`8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`.
See the donor's `review_tools/sword_body_drive_r7/reference_review.json` and
`review_tools/sword_horizontal_r1/README.md` for that provenance. Existing AI
motion approval is scoped source evidence, not universal animation quality proof.

Appearance comes from the protected Icon R85W scene (helmet10, gold lamellar,
team sleeves, long mantle and occupied standard), SHA256
`8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53`.
Both native rigs have the same 65 rest bones and parent relationships.
Replay the complete donor body/right-arm action, with the Icon's original
fingers and rigid palm sockets. No Varangian shield/sword/model is imported.
The Icon's original left carrying arm follows named corresponding motion phases.
Its shoulder follows chest yaw while retaining the original whole carrying-arm
orientation against torso tilt. A coupled shoulder/elbow solve lifts the actual
wrist 20cm, with the original whole grasp orientation, original elbow bend plane
and fixed segment lengths. Lower-arm and wrist local rotations adapt together;
the original fingers and rigid palm fit remain protected. No isolated weapon
translation repairs a missed grasp.

The first raw-basis transfer, R1, is preserved outside the checkout. Its actual
saved equipped audit rejects pole-floor intrusion (~16.4cm below zero), despite
zero sampled blade/body contacts and preserved palm mounts/fingers. The same
audit also found 0.112mm native calf-length drift. A source/candidate comparison
reproduces that drift in both original donor scenes, caused by small scale keys
(up to .0253%). R2 restores fixed native bone scales, preserving donor rotations
and locations; it does not widen test tolerances or resize the rig. Finger bases
remain exactly protected. `inspect_lengths.py` records that diagnosis.

`build.py` reproduces either revision on a fresh output directory. R1 is a failed
diagnostic, not a review candidate. The passing body checkpoint is R4 in
`D:/CodexArtReviews/icon_bearer_varangian_cut_r4`. Replay donor 25-70 at 85-130,
30 fps, with a separate initialization and settling tail for native cloth.
Preparation, strike, follow-through and recovery retain the donor timing.
R2 and R3 additionally revealed a 172.88-degree quarter-frame carrying-arm flip:
the fitter projected the spine bone's length axis as if it meant anatomical
forward. That axis is nearly vertical in an upright pose. R4 uses the actual
rest-relative chest rotation on anatomical forward `(0,-1,0)` and requires a
well-defined horizontal projection. Do not infer anatomical direction from
bone-local Y. The same saved-motion guard rejects R3 and passes R4 (maximum
quarter-frame movement 18.71 degrees, inherited from the donor's fast delivery).
R4 is the passing body checkpoint; R1/R2/R3 remain rejected diagnostics.
Initialization uses half-frame keys, active motion uses eighth-frame keys, and
the settled pose is held; this reduces redundant evaluation without dropping
strike samples. Default `build.py` now produces R4.

Native mantle and weighted banners use the accepted R85W/R84D recipes,
actual animated colliders, sewn targets and existing steady wind; pendants and
one conforming print follow simulation. No painted flutter or motion noise.

R4's native cloak crossed the actual helmet and standard. R5 adds their actual
geometry, current torso, belt hanger and sword as native collision surfaces,
retaining skinning/parents/constraints. It clears the helmet but flares too
much after the turn. R6 retains the exact passing R4 body, adds constant native
air damping 12 and a 10mm collision margin on the thin standard. Its cloak hangs
down again during recovery. No pose filtering or positional cloth repair.
Current review folder: `D:/CodexArtReviews/icon_bearer_varangian_cut_r6`.

Reproduce in fresh versioned folders, preserving every current artifact. Run
`build.py` with the headless Blender 4.4 runner, then `audit.py` on the body.
Save a byte-identical `_BODY_ONLY.blend` copy before cloth: the inherited recipe
rewrites its `_INPUT.blend` to store native caches. Use bundled Python
`stage_cloth.py --body-folder BODY --out FRESH_FOLDER` for a fresh cloth stage.
Run `bake_cloth_r6.py` on that stage's `_INPUT.blend` with
`--cape-air=12 --settle-drag --settle-cape-only --cape-sleeve-colliders
--cape-scabbard-collider --ground-collider`, then `audit.py` and `render.py`
on the resulting `_LOCAL.blend`. Earlier `bake_cloth.py`/`bake_cloth_r5.py`
reproduce the rejected cloth stages, not the final recipe.
Render arguments are `--out OUTPUT --step 1 --settle 30`.
Package actual frames using bundled Python `package.py --frames OUTPUT --out MEDIA`.
The wrappers hash their reused production recipes and never modify them.

Body checkpoint verified: 181 quarter-frame native poses, 46 integer equipped
surface samples, 32 preserved meshes, unchanged rest rig/fingers/palm attachments
and constant limb lengths. No sampled blade/body/standard crossing; pole lowest
point 3.48cm above zero. Entry/recovery native basis error 4.47e-7. Direct comparison
to the actual approved complete donor confirms all 21 copied body/right-arm bones
at 181 samples: maximum local rotation difference .0396 degrees (float precision),
translation difference 0. The other 44 bones are original Icon fingers/carry fit.
`fidelity.json` and `body_audit.json` bind this evidence to the body SHA.

Review-ready proposal: `CURRENT.json` identifies the exact final R6 scene,
source/body/cloth hashes and open items. The saved equipped audit covers 301
quarter-frame poses and 76 integer surface samples. All 76 decoded phases were
inspected from quarter, side, rear and game cameras; actual native detail frames
cover fastest delivery and cloth return. This is implementing-session self-review,
not author approval or full-speed playback observation.

Preview: `media/cut_two_angles.gif` and the sharper `media/cut_two_angles.mp4`.
Full four-camera playback is `media/cut_review.mp4`; all-phase sheets and receipts
are retained. Package with `py -3.13 package.py ...`, then
`py -3.13 compact_media.py --frames OUTPUT --out MEDIA`; Python 3.13 here has
Pillow and imageio_ffmpeg. The bundled runtime lacks imageio_ffmpeg and produces
GIF-only output. Both videos decode to all 76 frames at 30 fps; the inline GIF
is 576 x 400, fixed 96-color palette and 2.53 seconds.

Remaining: sampled cape/body/sleeve/scabbard surface intersections, author verdict,
then sprite export/native attack cadence/joins and installation. Own blade
orientation is measured separately (12.88 mean / 17.01 maximum degrees from
delivery plane). Numeric checks do not establish clinical ROM, continuous
collision, complete garment clearance or whole-unit acceptance.
