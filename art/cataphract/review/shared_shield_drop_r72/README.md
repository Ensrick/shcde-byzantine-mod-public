# R72: one shared shield drop

The author approved the R71 previews and clarified that one shield-drop animation
should work with all retained shields. This round swaps the 16 accepted shield
appearances onto the exact R71 teardrop carrier action. No new simulation, rig,
hand pose, rider/horse fall, cloth, spear, arrow or blood changes are made.

The direct bake cleared every shield/body sample, but the round rim landed
36.29 mm inside the floor. One round-family ground-contact empty supplies only
the necessary uniform vertical offset after release. All seven round designs
share this same geometry-derived fit; there are no separate design animations
or new simulations. The original carrier curves, rotation, X/Y path and timing
remain exact. The saved check verifies this offset does not deform the shields.

`scene_receipt.json` freezes the source, master scene and imported shield sources.
`check.py` evaluates every actual shield at 385 integer/half-frame phases, including
static source MASK results, against actual equipped body surfaces and floor.
It preserves original mesh/material hashes and source body samples, and verifies
the original carrier curves remain identical. These are sampled checks, not
continuous contact/containment or game acceptance. See `INCIDENT.md` for retained
import/check failures and bounded corrections.

Reproduce sequentially from the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shared_shield_drop_r72/build.py -Tag cat_r72_build
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shared_shield_drop_r72/check.py -Tag cat_r72_check -TimeoutSec 2400
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shared_shield_drop_r72/render.py -Tag cat_r72_render -TimeoutSec 3600
py -3 art/cataphract/review/shared_shield_drop_r72/compose.py
```

Native preview and author verdict remain separate from compatibility numbers.
No export, runtime wiring or game installation belongs to this round.

## Review evidence

Status: **3D-APPROVED shown previews**, 2026-10-08. Author: “Excellent.”
See `author_approval.json` for exact candidate/media and scope.
The exact master hash is `f29e6fd9dd36f61d6d9e4373c82460dfa1898268253f2bac700e0f84b03b0e8c`.
`saved_checks.json` covers 6,160 shield poses (16 designs × 385 phases):
zero sampled body/floor failures, at the documented 2 mm floor tolerance.
Original meshes/material values, complete body/rig samples and carrier curves
are preserved. Maximum shield rigidity deviation is 0.00091 mm. Round designs
share an identical surface and the same post-release support, maximum 37.407 mm.

- `cataphract_shared_shield_drop_r72.gif`: same drop, round and teardrop,
  97 decoded phases each at the source 40 fps, displayed every other frame.
- `cataphract_shared_shield_drop_r72.mp4`: same 97 native compositions,
  compact 409 KB video. All decoded phases compared to the native images;
  minimum PSNR 38.60 dB (`video_decode_check.json`, codec integrity only).
- `cataphract_shields_on_shared_drop_r72.jpg`: all 16 mounted appearances.
- `shared_drop_contact_angles_r72.jpg`: seven phases from two additional views
  per representative, including release, tumble and final ground contact.
- `visual_review.json`, `media_receipt.json` and `render_receipt.json` record
  inspected media, coverage and exact inputs. Initial rejected evidence remains
  recorded in `INCIDENT.md`; the initial render snapshot is historical only.

To keep the render bounded, `render.py` removes only unused R72 shield imports
from each in-memory preview after comparing all original evaluated meshes at
frame 1. It never saves this pruning into the master. The complete master is
checked separately across 385 phases. Native Cycles sprite-path lighting and
six-sample renders retain the original material values; no image generation or
painted collision corrections. All 238 native PNGs and decoded audit sheets are
retained in the scene receipt's scratch directory.

Visual coverage is the complete game-view action for the two shape families,
28 additional contact views and all 16 mounted appearances. Every other design
has sampled master contact checks; it does not have a separate full rendered
fall. This is the steel/lance/darker-Black assembly, not all weapon, coat, gilded
or team combinations. Shared released-shield motion remains proposed; R71's
shown approvals are preserved. No continuous collision/containment proof,
export, installation or in-game acceptance is asserted.
