# R92 — original Cataphract body assembly and neck continuation

R91 is rejected by the author: detached head/neck, distorted shoulders and a
different body position from the lamellar outfit. Preserve commit `b7c454b4`, its
native scene, receipts, images and Downloads archive. This round starts again
from unraised R89 (`2d3e436e`), not from either R90/R91 geometry correction.

The reference is the author's preferred fitted Cataphract full Nordwar Torso and
boots, in `horse_scale_r91`. This is local fitting/reference evidence, not proof
of universal animation quality. Human-authored asset attribution remains:
Fantasy scaled armor by nordwar, CC BY 4.0,
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276

## Findings and correction

`diagnose.py` evaluates the real masked mesh with persistent original vertex IDs
and measures only vertices referenced by rendered polygons. Unused legacy head
vertices polluted earlier bounds; do not use them as an anatomical selection.
The existing exposed neck ends above the armor opening. The Cataphract's helmet
conceals that interface; its hidden head is not proof of an exposed-neck fit.

Although weighted bind frames are compatible, the recipient's evaluated arm
pose is different. 1,529 actual torso vertices differ from the donor by more
than 2 mm; the maximum coordinate difference is 262.85 mm. Copying raw armor
alone and checking head hashes did not answer the author's visible complaint.

`assembly.py` imports the actual Cataphract rig and freezes its complete original
pose on a separate static carrier. The source torso is preserved exactly,
including shoulders, sleeves, coat, original topology, UVs and weights; its
evaluated world geometry must match the actual donor within 2 micrometers.
The original Mameluke rig/actions are retained. Hidden original outfits stay on
that original rig. The visible glove's additional twist skin bone is retained
with the same bind and lower-arm-relative twist, not discarded.

The labeled nonempty neck selection was inspected before editing. Only 170
existing lower-neck vertices change: a smooth extension into the original
collar, tapered below bind Z1.435. No tube, skin-painted tunic, raised shoulder
caps, remesh, new UVs, finger edits or moved face/scalp. Existing head topology,
UVs and weights remain. Saber and shield preserve their original calibrated
palm/forearm-relative mounts under the new posture. All ten appearance sets
remain available.

## Reproduction and review

Run headlessly from this private checkout using `run.ps1 -Stage STAGE -Tag UNIQUE`.
Use a new tag/output after any failed trial; logs refuse overwrites.

1. `diagnose` records actual source anatomy and isolated source neck views.
2. Bundled Python `select.py` generates the labeled original neck selection.
3. `bind_probe` records additional weighted controls absent from the donor.
4. `trial` assembles in memory and renders front, both sides, back, quarter and
   the unconcealed actual neck. Inspect all six before proceeding.
5. `build` guards unrelated meshes, original rigs/actions, shader graphs,
   packed images, scoped attachment states and all ten palette sets, saves and
   reopens the separate native candidate. Its receipt must equal the trial.
6. `render` produces fresh saved-native mounted and unconcealed neck proof.
7. Bundled Python `compose.py` arranges actual frames without repainting them.

Native Cycles CPU with the existing `hoplite-b` sprite lights; reduced samples
for review. Detailed bow substitution is render-only and hash-pinned to R74.
No game, Steam, desktop, sprites, runtime or deployment.

**Scope:** static assembly and neck fitting, author verdict pending. This new
carrier is not yet connected to the preserved Mameluke animation bank. Full
motion adaptation/clearance, variants/team/loadout gallery, mounted bow audit
and game integration remain open. Do not silently route sprites to the old
canonical rig: this scene explicitly names `Mameluke_R92_actor_rig`.

See `INCIDENT.md` and machine-readable receipts for actual check coverage. This
is a single-agent self-review, not an independent review or author acceptance.
