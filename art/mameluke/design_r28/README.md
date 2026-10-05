# R28 — supplied Seljuk eagle shield

Uses the author's newly downloaded `seljuk-shield-eagle-re-export.zip`.
R27 cloth scene remains frozen. `design_r27/shield_probe.py` imported the
original FBX independently, linked original supplied diffuse (sRGB), roughness
and normal (Non-Color) maps and packed them. AO is retained in the extracted
source folder, not multiplied as baked shadow into the rendered albedo.

The donor has no usable strap or center handle. `build.py` retains the existing
plain R16 center grip and hides its rejected Viking shell, rim and boss. The
new original mesh fits rigidly at 520 mm diameter. Front is source -Y; the
original hand-local grip channel supplies center and vertical axis. The plane
is 44 mm outward from the fist grip and turned -15 degrees about that channel
to clear the unchanged sleeve and elbow. `fit_probe.json` records the auditions;
the first 600 mm fit crossed the arm/body and was rejected. The final back
surface sits about 34 mm outward from the fist grip to make room for the handle.
Bone parent is the existing `hand_l`. No fist coordinates, finger poses,
wrist/arm rotations or other body/equipment details are changed.

Source archive/FBX hashes, source dimensions, fit matrix, grip landmarks and
license/source identification status are in manifest/source receipt. This is
local art review; user-downloaded donor redistribution clearance is not claimed.

Run headless sequentially via `art/varangian/gear/run_blender.ps1`:
`build.py`, `verify.py`, `render.py`. The committed final audition is an input
to `build.py`; `fit_probe.py` can re-audition it without changing the candidate.
All large scene/render/archive files are
on D: at paths recorded in manifest. `verify.py` independently reopens both
checkpoints and protects every source mesh/UV/weight/normal, shader graph,
local transform/parent binding and rig pose/rest. Visible original world
transforms also remain; hidden retired parts may have stale dependency-graph
world matrices, so their exact local/bone bindings are checked instead. Only
original shield-shell visibility may change.
Check actual front, quarter, side, rear and mounted images before accepting.
Attachment checks and zero static body/horse crossings are not evidence of
complete gait/attack fit; animation review is still required before export.
No sprite export, game launch or deployment in this round.
