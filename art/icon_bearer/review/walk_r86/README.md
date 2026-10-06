# Icon Bearer R86: raised-standard walk on the current outfit

Author direction: "a one-handed raised-standard walk" (2026-10-01, DESIGN.md "Icon Bearer long
mantle"); "Let's see walk" (2026-10-05). Status: **ACCEPTED by the author 2026-10-05: "Excellent, next!"**
(3D motion and cloth; the cape loop seam below was shown before the verdict). Not a FINAL or sprite export.
No sprites, atlas, runtime or game files.

## Sources

| Role | File | SHA-256 |
|---|---|---|
| Appearance (cape accepted 2026-10-05) | `D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend` | `8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53` |
| Motion donor | `art/shared_humanoid/assets/UAL1_Standard.glb`, Quaternius CC0, `Walk_Formal_Loop` | `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997` |
| Posture, grip, sword mount | `IB_Alert_Vertical_R48` (R49 accepted "Excellent!") inside the R85W scene | |

Donor audition: `art/reference_workflow/cases/donor-ual1-walks-ib/` (Walk_Loop and Walk_Formal_Loop share
the leg motion; Formal keeps the arms close and the bearing upright, chosen for a standard bearer).

## Method

Body (`tools/build_walk_r86.py`, run on a copy of R85W):
- Walk_Formal_Loop retargeted onto `Shared_Humanoid_CC0_Rig`, 32 samples per cycle, layered on the
  R48 alert spine/neck orientation (lean 13.1 deg in the donor, 1.4 deg after), keep shares
  core/legs 1.0, spine .7, neck .5, right arm .6 of the donor swing around the alert right arm.
- Feet locked to a moving ground (Hoplite B3 method, `b1.lock_feet`, cyclic).
- Game timing: Bedouin healer walk, 32 samples a 0.8 s cycle = 24 frames at 30 fps
  (`art/hoplite/CARRIER_BEDOUIN_HEALER.md`). Blender cloth steps per frame, so the scene stays at the
  30 fps the accepted cloth recipes were tuned at.
- Standard: world-vertical and facing forward (the alert's orientation), carried by the chest with
  12 percent of the donor's fore-aft hand swing. The fist holds the pole 32 cm nearer the butt than the
  alert grip and rides at chest height in front of his left side, elbow by the ribs. Two rejected
  intermediate placements kept the alert grip point and raised the fist 19-24 cm: the level-wrist
  power grip then forced the upper arm out horizontally (body previews `.bak.v2`, `.bak.v3`).
  The pole is a plain cylinder, so the measured R64 palm mount is kept and only turned about the
  pole axis (kit shaft search, `ib_common.smooth_left`, wrist 0.5-1.3 deg by the kit measure).
- Sword: the alert's drawn-sword mount on `hand_r`, unchanged.
- Lead-in frames 1-25 ease from the R82 frame-1 pose (where every cloth Basis was captured) into the
  walk; they are a cloth warm-up, not reviewed motion. Six cycles follow; the last is the review cycle.

Cloth (`tools/bake_walk_cloth_r86.py`):
- Cape: the accepted R85W solver copied verbatim (Blender 4.4 Cotton, quality 12, collision quality 8,
  195 sewn neckline vertices, zero goals on the 3770 free vertices, the five actual animated body
  colliders, cape-only Wind 5 / Flow 0). Sewn targets follow `spine_03` with R85W's one-substep
  pin-lead compensation. R85W's post-cut recovery drag is not used (air 1, the Cotton value).
- Banners: the R84D proxies copied verbatim (sewn crossbar edge, soft .20 goals, Wind 65 / Flow 1,
  dense standard collider); targets follow the standard. Pendants are rigid followers of their
  simulated cages and the eagle print conforms to the main banner, exactly as R84D.
- No output filtering, projection or loop blending.

## Results

Candidate: `D:/CodexArtReviews/icon_bearer_walk_r86/icon_bearer_walk_r86_LOCAL.blend`, SHA-256
`9be13287cedecd66a321ec58494c06c9789e926b1049cdbd15c3e5d135154401` (keep its `blendcache_` folder).
Review loop: frames 65-89 (the 24-frame window whose ends match best). Media in the same folder:
`walk_review.gif` (real time, four views), `walk_sheet_{quarter,side,rear,game}.png` (all 24 decoded
frames per view), receipts `body_receipt.json`, `receipt.json`, `audit.json`, `render_receipt.json`.

| Check | Coverage | Result |
|---|---|---|
| Feet | 32 samples, treadmill lock | planted drift 0.0 mm, pelvis drop 6.5 mm max, stride 1.17 m a cycle |
| Keyed replay vs solved | 2 cycles x 32 samples | pose 0.04 deg, standard and sword mount < 0.001 mm |
| Left grip | 32 samples | wrist 0.5-1.3 deg (kit measure; the approved alert reads 106 deg on the same measure), fist turned ~146 deg about the pole vs the alert grip |
| Standard | 32 samples | butt 223-264 mm off the ground; no contact with legs, body, armour, sleeve or helmet |
| Sword | 32 samples | lowest point 0.161 m above ground; no contact with legs, feet, body or sleeve |
| Sewn edges | every walk frame | cape neckline 0.0003 mm, banner edges 0.0004 mm from targets |
| Cape vs body and gear | 13 sampled frames, rendered thickness | 0 triangle pairs with body, lamellar, arms, sleeves, legs, boots, sword, scabbard, hanger, standard, helmet |
| Cape self-contact | same 13 frames, raw surface | at most 17 pairs (R85W cut, accepted: 57) |
| Banner vs helmet | same 13 frames | 0 |
| Loop seam | frame 65 vs 89 | banners 0.13-0.44 mm RMS (clean); **cape 31 mm RMS, 171 mm max at the hem** vs 19 mm typical frame step |

The cape is not periodic cycle to cycle (49-75 mm mean RMS between consecutive cycles): the legs strike
the long free hem. The chosen window is the best natural seam; nothing is blended. At game scale that
is about a 2 px average, 10 px worst hem hitch once a loop. Fix if the author sees it: more cape air
drag (changes the accepted cape look) or a short seam crossfade (blending; needs the author's OK).

Visual review (agent): all 96 frames opened. Upright stride, standard carried upright and raised,
sword low and forward, cape trailing and swinging, banners swaying. The seam frame pair 88 -> 65 shows a
modest change in the cape's spread. The side view crops the top finial (framing only).

Author review pending. Superseded body placements: `.bak.v2` (pole at the alert's side, fist raised
19 cm) and `.bak.v3` (24 cm): upper arm forced horizontal. The first cloth run's cape cache
(`blendcache_..._INPUT.bak.v1`) is the cape used here, reused verbatim after a reporting bug; the second
run was stopped by Claude Code's background-shell memory reaper at frame 29 (`.bak.v2`).
