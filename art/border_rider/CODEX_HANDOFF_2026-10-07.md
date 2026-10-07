# Codex hand-off - Border Rider (2026-10-07)

From Claude (Opus 5.5, Border Rider chat) back to Sol/Codex. The author asked for
this hand-off after Codex's usage reset. This file plus the **"Road to in-game"**
tracker at the top of [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md) are the state of
record; every round folder has a README with its exact command, checks and verdict.
Nothing below is exported or installed.

## Start here

Read root `AGENTS.md`, `CONVENTIONS.md` (shared checkout: stage by pathspec, never
`git add -A`), `art/AGENTS.md`, then this file, the tracker and
[CURRENT_ART.json](CURRENT_ART.json). Other sessions have uncommitted edits in
`art/border_rider/` that are not Claude's (`finish_private_shadows.py`,
`pack_private_atlas.py`, `render_private_frames.py`, `review_private_shadows.py`,
`team_mask_pixels.py`, `rest_fidget_r27_receipt.json`, deleted `review/*` media):
they were there before this session; Claude did not touch them.

## Author decisions since Sol's 2026-10-05 hand-off

- **Round shield stays; teardrop rejected:** "I changed my mind on that shield, keep
  him with a round shield. This one clips too much." (R90/R91 are history.)
- **Cape look approved** on R92: "Great! I like it." The cape was then carried to
  every action; each approval is quoted in the tracker.
- **Melee, 2026-10-06** (on the six-angle melee video): "He needs to recoil the weapon
  back more and turn his shoulders out and in to make the strike more convincing.
  Then we need a second attack animation where he holds the spear underhand and stabs
  down." -> R117 and R118, both approved 2026-10-07: "Great!"
- **New direction, 2026-10-07, verbatim:** "Make note we need a more middle stab
  attack that will work for Low, Then we'll need high and middle".
  Reading to confirm with the author before building: attacks by target height.
  First a stab aimed more at the middle that also serves for low targets, then
  separate high and middle attacks. Whether these replace R117/R118 and the old R40
  overhand pair in the 18-phase melee loop is not yet decided.

## What exists (3D-APPROVED unless noted; none exported or installed)

| Action | Cape round (review folder) |
| --- | --- |
| Riding shot, 8 aims | `mantle_round_r92` (forward), `cape_front_right_r95`, `cape_right_r96`, `cape_rear_right_r97`, `cape_rear_r98`, `cape_rear_left_r99`, `cape_left_r100`, `cape_front_left_r101` |
| Standing shot, 8 aims | `standing_cape_r94` (forward), `stand_front_right_r102`, `stand_right_r103`, `stand_rear_right_r104`, `stand_rear_r105`, `stand_rear_left_r106`, `stand_left_r107`, `stand_front_left_r108` (R108 sent, verdict not separately given) |
| Gallop / attentive stance / relaxed idle | `cape_gallop_r109` / `cape_stance_r110` / `cape_idle_r111` (10.67 s cycle) |
| Victory cheer | `cape_cheer_r112` |
| Ordinary / arrow death (play once) | `cape_death_r114` / `cape_arrow_death_r115` |
| Low jab, deeper recoil + shoulder turn | motion `jab_shoulders_r117`, cape `cape_jab_r117` |
| Underhand (palm-down) downward stab | motion `underhand_stab_r118`, cape `cape_stab_r118` |
| R40 overhand two-thrust (first attack) | **No cape, old procedural shield.** Separate code-built action; likely superseded by the height-based attacks (confirm) |

R113 (`cape_melee_r113`) held only the R47 low jab, not both attacks; superseded by R117.

## How the cape is built: one command per action

`art/border_rider/candidates/shared_mount/run_cape_action.ps1` (run from the repo root):
capture -> six-cycle cloth bake -> cleanest loop-cycle probe -> loop -> fresh-file
audits -> video. Same scripts and settings as the approved R92 cape; output goes to
`review/<folder>` with `_work` junctioned to `D:\CodexArtReviews\border_rider_review_scratch\<folder>`.

- Code-built actions: `-Shot riding_shot|stationary_shot|idle_shot -Aim <adapter module>`
  (aim modules `riding_*_r8x`, `gallop_rest_r109`, `stance_upright_r110`, `idle_relaxed_r111`).
- Saved baked scenes: `-Baked <scene.blend> -SpearInHand -FitLimit 0.13` via
  `capture_baked_r112.py` (cape placed from `review/cape_baked_r112/cape_reference.json`).
- Deaths: add `-OneShotHold 60` (play once, hold on a ground collider, wide camera).
- Shield clearance 0.02 m is the default since R95.
- Six-angle review: `render_views_r116.py` + `compose_views_r116.py`.

New melee motion uses the R47 procedure on `review/body_jab_r46/_work/...R46.blend`:
`straight_jab_r117.py` / `build_straight_jab_r117.py`, `underhand_stab_r118.py` /
`build_underhand_stab_r118.py` (shape, body overlay, key probe, bake, checks), then
`shield_swap_r117.py` (approved round Chi-Rho shield, mounted as R51 did), then the cape command.
Measured limits: the native shoulder guard is -60 to +80 deg; with the palm down the
lance hand only reaches about 1.54-1.67 m high in front of him, so steeper or lower
stabs need the torso, a different grip or a reachable target (R118 README).

## Known limits and lessons

- Residual cape-into-armour crossings at the front edges by the shoulders were in the
  approved R92 video. R93 tried three collider changes; all were worse (thin exact
  strip colliders snag, shrinking the hulls opens holes). Keep the R92 colliders.
- The Border Rider build chain pins exact bytes of shared sources, including
  `art/hoplite/gear/sleeve_colour.py`; any edit there stops every Border Rider capture.
- Baked scenes keep their own equipment (R51 shield mount, R44 live armour).
- Relaxed guards are recorded per round: R117 straight-path 7.5 cm, R118 drop >= 10 cm,
  per-action fit limit 0.13 m for lance actions, pre-existing approved elbow contacts
  accepted only up to their measured values (R110, R111).
- The deaths show armour and arm crossings during the fall; the author approved them.

## Next, in order

1. Confirm the reading of the 2026-10-07 direction, then build the middle stab that
   also works for low targets, then the high and middle attacks (R117/R118 procedure).
   Decide with the author which attacks fill the native 18-phase melee loop (hits at
   phases 8 and 17, `MELEE_ENTRY_ROUTE.md`) and whether R40 is retired; per-height
   selection is runtime routing work, separate from art.
2. Eight-facing sprite export of every approved action with the cape and round shield
   (layers, team colour, shadows), then install with a receipt for the author's in-game test.
