# R132 bow-to-spear transition motion draft

**PROPOSED, first motion review. Not approved, exported or installed.**
R130 attack and R131 equipment-state approvals remain unchanged.

[Three-angle native preview](bow_to_spear_r132.mp4) shows the full 2.8-second
switch three times, at 30 fps: left stows the bow in the saddle case, right
reaches back for the spear, then brings it around to the forward ready position.
Whole-cycle sheets show [left](left_whole_cycle.jpg),
[right](right_whole_cycle.jpg) and [rear quarter](quarter_whole_cycle.jpg).

## Review caveats and next correction

- The late spear recovery still turns too quickly: maximum actual native arm
  step is 28.934843 degrees between consecutive 30-fps frames. Do not call this
  a smooth or final transition; refine the coupled shoulder/elbow guide next.
- The existing cape surface follows the chest rigidly in this motion draft.
  New cloth collision/simulation is not baked. Spear sling/release and full
  bow/case/shield/body clearance still need an equipped motion pass.
- This is one stationary transition, not the riding transition or reverse
  spear-to-bow switch. Native carrier budget/routing, facings, variants and
  atlas layer/pivot/mask export remain open. Nothing changes melee DPS.
- Opening this scene is not an in-game test. Author review remains pending.

## Sources and reproduction

`build_receipt.json` pins the immutable R131 equipped stationary bow source,
R130 native medium ready endpoint and candidate by SHA-256. The solver starts
from their whole poses and fits both complete calibrated arm chains to weapon
targets; it retains the original finger bases and limb lengths. The left reach
uses a connected seated side/back lean and turn. The right pickup initially
grasps 20 cm higher on the shaft and slides to the approved forward grip.
Rejected infeasible targets are recorded in [INCIDENT.md](INCIDENT.md).

Human-authored reference: Quaternius **UAL1 PickUp_Table**, CC0, installed
`art/shared_humanoid/assets/UAL1_Standard.glb`, SHA-256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
Its complete multi-angle source was rendered and inspected in
`art/reference_workflow/cases/br_stow_reference_r132/`. It supplies a qualitative
reach/recovery timing reference, **not** an exact mounted stow/draw donor or
proof that this generated motion is good.

Run headless `art/varangian/gear/run_blender.ps1` separately with these scripts
in `art/border_rider/candidates/shared_mount/`, in this order:

1. `transition_r132.py` (solve; optional `--measure` / `--measure-right`).
2. `build_transition_r132.py` (native editable skin and rigid equipment).
3. `verify_transition_r132.py` (reopen and measure the actual candidate).
4. `render_transition_r132.py` (full equipped native Cycles review).
5. Run `compose_transition_r132.py` with Python to assemble the video/sheets.

`--keys` is an optional preliminary render/composition mode, not final coverage.
The native scene and source assets remain in ignored `_work`; licensed models
must not be redistributed as raw geometry. Public media contains renders only.

## Actual checks

Reopened candidate: 169 integer/half-frame samples, zero tested local arm guard
flags, zero source-visibility leaks, original finger basis retained, and 17
protected static meshes unchanged. Outfit inverse skin binding differs from the
first source surface by at most 1.20 micrometres; original hands by 1.60
micrometres. The part builder's explicit source vertex indices and original skin
weights were used; no proximity-guessed weights or rebuilt fingers.

Source hashes remain unchanged. Native materials/textures were carried through
the assembly; no image generation, repainting or optical-flow interpolation.
These tests do not certify collision freedom, smoothness or visual acceptance.
See `saved_audit.json`, `native_frames.json` and `media_receipt.json` for scope.
