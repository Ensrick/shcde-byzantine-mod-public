# Border Rider mounted victory salute — R52 draft

Author: "Good, now how about a victory animation?" The preceding approval accepts
the Sentinel shield appearance on the rider. Keep that assembly and all seven
pattern options; the motion preview uses Chi-Rho with red team color.

Four-second action: raise the lance from the saved spear-ready stance, two
coordinated small lifts, then return to the same stance. Original cupped fist,
palm/socket, lowerarm shield mount, source geometry/materials, seated pelvis,
legs, horse/tack and native right-arm constraints are protected. This is a new
review action, with no attack, bow, source scene or installed sprite replacement.

Reference: Quaternius CC0 UAL1 `Dance_Loop`, original
`art/shared_humanoid/assets/UAL1_Standard.glb`. Neither free local UAL1 nor UAL2
Standard includes a dedicated mounted victory clip. The whole-body source gives
hand-lift, chest/head rhythm and timing. Its chest/head motion is reduced for a
seated soldier; native guarded arm gestures replace the dance arms. It is a
limited adaptation, not cavalry mocap or proof of convincing animation.

Sources/candidate hashes and allowed bones: `build_receipt.json`.
Static pose fitting history: `probe.json`, `probe_v2.json`, `proof/`, `proof_v2/`.
The first probe had large target errors and is not the final gesture. V2 fits a
different reachable range, permits existing guarded forearm roll and reduces
the raised wrist request to 15 degrees flexion / 8 degrees deviation. Native
constraints are unchanged. The original spear-ready entry/exit retains its
existing wrist pose rather than jumping to the new salute profile.

Native candidate: `_work/Border_Rider_Mounted_Lance_Salute_R52_DRAFT.blend`,
97 keys at 24 fps (96 intervals/four seconds). Source R51 is unchanged. Scripts:
`../../candidates/shared_mount/victory_r52.py` (key proof),
`build_victory_r52.py` (build/check/render modes), and `compose_victory_r52.py`.
Run headlessly through `art/varangian/gear/run_blender.ps1` with the appropriate
R51 source for build, or saved R52 candidate for check/render. Python/Pillow
composes actual native atlas-light Cycles frames into the review GIFs.

Checks are in `saved_checks.json`. Fresh saved samples test original fist shape,
fixed non-editable bone locals, no head/spine offset/stretch, native joint guards,
weapon/shield mounts, fixed evaluated horse/tack, loop closure/continuity, and
sampled shaft triangles against horse/outfit/new shield. The first saved attempt
failed a head translation gate. The world-rotation setter now explicitly restores
source local translation/scale on head and spine before baking; the gate was not
loosened. Numeric checks do not approve the motion. Full body/cloth self-collision
and continuous collision freedom are not certified.

Review clips use 48 actual samples of the four-second action, with an exact
four-second GIF period. Three angles show the full horse, lance and rider.
Author review pending. No game export/installation: the Horse Archer carrier has
no dedicated native celebration art block, so a later exact-tagged runtime route
is needed for victory/cheer triggers. Do not overwrite its native idle/attack art
to make this draft play.

Result: 193 fresh-saved half-frame samples passed, preserving 61 unedited bone
locals and 1,018 original rigid-fist vertices. All 49 sampled shaft-vs-horse,
outfit and shield tests had zero triangle crossings. Loop rotation closure is
0 degrees; largest measured arm/chest joint rotation speed is 286.65 degrees/s.
Original mesh/material fingerprints and native guards passed. All 144 native
render frames passed full-figure alpha-bound checks; the four GIFs each decode
to 48 frames and exactly 4,000 ms, with sizes below 3 MB. Key stills from all
three views and the preview GIFs were inspected; author motion review pending.
