# Fire Siphoner placeholder

## Current approved art and game assembly — 2026-10-03

The latest accepted source is
`finish_r1/fire_siphoner_final_art_r1.blend` with the synchronized registry in
`finish_r1/final_receipt.json`. See [finish_r1/HANDOFF.md](finish_r1/HANDOFF.md).
It supersedes the historical pending-review notes below. The author now
authorizes the game build. [game_r1/README.md](game_r1/README.md) tracks export,
private animation routing, checks and deployment; consult its final install
receipt to distinguish staged work from installed work.

The first assembly is now **installed (ByzantineUnits 0.1.38, 2026-10-03)**:
3,496 frames, eight-facing private animation banks and separate nozzle metadata.
Offline checks passed; the author has not yet reviewed this assembly in-game.
See [game_r1/install_receipt.json](game_r1/install_receipt.json) and
[the test checklist](game_r1/IN_GAME_QA.md). It uses the saved bearded option;
the independent clean/bearded spawn bag and flame stream are still pending.

The latest **approved footwork art** is [firing_candidate/r3](firing_candidate/r3/README.md):
RIGHT foot steps back first, then LEFT moves forward; the wider +/-18-degree aim
poses remain. It supersedes R2's left-first request, but is **not installed**.
It retains the approved head-local plume animation for review. New native plume
bakes failed held-shape matching and are not integrated; their physics dependency
remains unresolved. The author approved the shown footwork on 2026-10-03;
retain the approved source plume for this baseline. Sprite export and explicit
rest/ready runtime routing are next; this approval does not certify failed bakes.

**Author's latest requirement:** the fire effect is separate from the model.
No flame geometry or fire frames are baked into the character atlas. The actual
nozzle rim supplies a separately exported per-frame attachment; the effect's
appearance, visibility, timing and mechanics are independent work. Preserve the
completed body/device/plume animations while developing that effect.

The first [separate flame visual prototype](flame_candidate/r1/README.md) now
exists: native game flame sprites instanced into a short animated stream, with
eight-direction and low/middle/high offline previews. Its independent Unity
renderer compiles and the C#/preview particle plans agree. **Not installed; no
damage, ignition or attack hooks yet.** The author approved its shown appearance.
The separate world-space trace/burst controller now passes 38 offline checks;
see [world progress](../../runtime/fire-siphoner-flame/WORLD_PROGRESS.md) for what
is implemented and what still needs native integration. No current-game change.

The source contains nordwar's Fantasy scaled armor and ghostnoface's Procedural
helmet test 10. Their CC BY 4.0 attribution and modification records remain in
`CREDITS.md`. The old generic prepared-gear detector does not identify these
baked composite meshes; an empty detected list is not a claim of no third-party
assets. The final model hash and the existing attribution records are retained.

## Current review checklist — 2026-10-02

Latest transition/plume candidate:
[transition_cloth_r1/README.md](transition_cloth_r1/README.md).
The separate R2 master adds 18 art joins, a current-grip walking fit and native
proxy-driven plume Cloth for 27 living clips/joins. Original model data and
353 actions are preserved. Fresh half-frame checks pass; new visual author
review and sprite/runtime integration remain separate. No install or game launch.

Current relaxed correction:
[idle_candidate/downward_r2/README.md](idle_candidate/downward_r2/README.md).
The author rejects the upward relaxed R1 and reaffirms the approved low,
point-down carry. R2 starts from that carry; the alert R1 is a separate draft.
Eight facing directions are a render step, not eight separate idle animations.

Current alert-idle preview: [idle_candidate/alert_review_r1/README.md](idle_candidate/alert_review_r1/README.md).
This displays the existing alert action on the cleaned inspection checkpoint,
preserving the downward rest and approved fidget. Alert approval remains pending.

Current cosmetic cleanup: [artifact_cleanup/README.md](artifact_cleanup/README.md).
Two floating donor-armor fittings beside the waist are removed in a separate
model copy. The siphon, remaining armor and all animation keys are unchanged.
Downward R2 uses this cleaned model; its upward idle rerender is superseded.
Retain the original checkpoints.

Author accepts the second vertical bash preview: "That's great". Preserve both
melee candidates. This is animation review approval, not runtime/export approval.
The unit cannot climb ladders or dig moats; those actions are outside its set.

Remaining current-model review/integration:
- Relaxed and alert idle loops, all eight facings; historical placeholder idles
  are not approval of the revised model and grips.
- Existing firing raise/hip-fire/return motion: verify its fit against the current
  approved model/grips and elevation versions. Do not list a whole new firing
  cycle as missing. An alert/ready idle draft already exists; review its suitability.
- R2 ranged and melee deaths with siphon drops approved (checkpoint 384cc90).
  Trim unnecessary pauses for game timing; preserve synchronized props and final corpse/blood.
- Victory/cheer R1 accepted: "That'll do" (checkpoint 1cb2241).
  [cheer_candidate/README.md](cheer_candidate/README.md). Preserve this action;
  developer-button wiring and game timing remain integration work.
- Walking reaffirmed as acceptable: "The walking was fine". Preserve the
  existing gait and carry; no walking redesign requested.
- Weapon-inspection fidget accepted: "Good" (checkpoint d171d8f).
  The downward quiet rest is preserved; alert/ready idle remains to review.
- Plume cloth is staged in the separate transition candidate above, with wind
  and noise off. Review its previews before sprite export; historical scenes
  retain their original rigid plume. R2 death scenes remain separate.
- Check action transitions, then render all required facings, team masks and
  shadows and wire timing, sounds and state selection. No install yet.

Reserve run R6 was accepted for now. First diagonal bash is preserved as a
review candidate; the request for a second bash alone does not approve it.

**Current art work (2026-10-01):** the approved revised model/materials live in
`carry_candidate/r22/`, and the accepted static low firing hold in
`aim_candidate/r24/`. The separate increased-speed running action is under
[run_candidate/README.md](run_candidate/README.md), with the R6 carry accepted for now.
The new two-handed melee bash is under [melee_candidate/README.md](melee_candidate/README.md), pending animation review.
The older placeholder/action descriptions below are historical; do not rebuild
over the revised model or treat them as approval of the current animations.

`Fire_Siphoner_Actions.blend` starts from the fitted brass-lamellar outfit on the uniform-scale body. The hand siphon is an editable low-poly brass chamber, long tube, flared nozzle, pump crossbar, and offset support rail. It is a schematic prop rather than a reconstruction of a historical mechanism. The right glove uses the corrected B3 power grip; the left glove wraps the side rail. Both hands stay seated on named sockets in `attachment_frames_fire_siphoner.json`, copied into this folder rather than altering the shared gear manifests.

| Action | CC0 body motion | Fire Thrower carrier | Review |
|---|---|---|---|
| `Fire_Siphoner_Rest` | UAL2 `Idle_Lantern_Loop` | Standing rest phases 16–40, slots 655–679, 4 updates per entry | `review/rest_sheet.png`, `review/rest_game_timing_40fps.mp4` |
| `Fire_Siphoner_Aim` | UAL1 `Idle_Loop` with a braced two-hand lift | Ranged phases 1–32, slots 384–639; phase 19 is the stock projectile release beat | `review/aim_sheet.png`, `review/aim_game_timing_40fps.mp4` |
| `Fire_Siphoner_Walk` | The base rig's upright, world-space retargeted walk, with planted feet and a steady two-hand carry | Walk phases 0–15 plus 16 halfway `x` poses, eight facings, slots 0–127 plus `x` | `review/walk_sheet.png`, `review/walk_game_timing_40fps.mp4` |
| `Fire_Siphoner_Alert` | A near-still ready stance with subtle breathing and left/right glances | Alert phases 1–16, slots 640–655, one front-facing block; phase 16 joins rest phase 16 exactly | `review/alert_sheet.png`, `review/alert_game_timing_40fps.mp4` |
| `Fire_Siphoner_Melee` | A two-handed sideways club with the siphon tube, torso windup, body drive, and planted recovery | Melee phases 1–32, slots 128–383 in eight facings; the hit sound is at phase 5, 3 updates per phase (4 when the same block attacks a building) | `review/melee_sheet.png`, `review/melee_game_timing_40fps.mp4` |
| `Fire_Siphoner_Death_Arrow`, `Fire_Siphoner_Death_Back`, `Fire_Siphoner_Death_Forward` | B3-based collapses with close-set arms, a separately falling siphon, blood, and a thick chest arrow in the first block | Three 24-phase, eight-facing blocks at slots 680–871, 872–1063, and 1064–1255; phases 1–23 advance at 3 updates each, phase 24 holds 180 updates | `review/deaths_sheet.png`, `review/deaths_game_timing_40fps.mp4` |

**Metal look (the author, 2026-09-27: every helmet looks metallic, brass keeping its colour).** `fs_look.py`, at
render time (the .blend is not edited): `metal_look()` makes the helmet polished brass (metallic 0.9, roughness
0.3) and the coat's plates and shoulder guards softer brass (0.6, 0.45, as Sol's lamellar is on every unit so it
cannot blow out into white blocks at the game scale), their colours kept, and `review_render(scene)` renders the
reviews as the in-game sprites are, Cycles with the sprite rig of `art/hoplite/sprites/` (Workbench shows no metal
as metal). `render_fire_siphoner.py`, `render_core.py` and `render_deaths.py` call both; an in-game atlas built
from this .blend calls `metal_look()` after opening it. Before and after, with the clipped pixels counted in the
8 facings: `review/helmet_look.png` (`look_helmet.py`, then `py -3 art/fire_siphoner/compose_look.py`).

The clips were retargeted in world space through `anim_cookbook.retarget_action`, then layered over the upright outfit stance. Both action loops move the body and keep the feet planted. The aim review MP4 uses the carrier's 7-update prepare, 2-update aiming, and 3-update recovery holds, including the long phase-32 hold. `review/hand_grip_sheet.png` checks the new two-hand grip. `fire_siphoner_report.json` records per-phase body, wrist, knuckle, and socket measurements.

The aim revision levels the nozzle at the phase-19 release beat: its measured elevation is +4.48 degrees, the tip is 1.125 m above the ground, and the foot spread opens from 0.212 m to 0.397 m. The pelvis moves slightly forward and down as the feet brace apart. The grip remains planted on both sockets; the aim loop moves 16 body bones and has a 1.91-degree closing seam.

Stock Fire Thrower logic launches one projectile at phase 19; the requested visual pose does not add a flame spray or change that logic. No team colours or sprites are authored here.

Build and review from the repository root, with one Blender process at a time:

```powershell
pwsh -File art/outfits/run_blender.ps1 -Blend art/outfits/outfit_fire_siphoner.blend -Script art/fire_siphoner/build_fire_siphoner.py -Tag fire_build
pwsh -File art/outfits/run_blender.ps1 -Blend art/fire_siphoner/Fire_Siphoner_Actions.blend -Script art/fire_siphoner/render_fire_siphoner.py -Tag fire_render
py -3 art/fire_siphoner/compose_fire_siphoner.py
```

To render only the corrected aim review, pass `-ScriptArgs '--aim-only'` to the render command before running the composer.

The core states append to this blend rather than rebuilding the approved rest and aim. From the repository root:

```powershell
pwsh -NoProfile -File art/fire_siphoner/run_blender.ps1 -Script art/fire_siphoner/build_walk.py -Tag fire_walk_build
pwsh -NoProfile -File art/fire_siphoner/run_blender.ps1 -Script art/fire_siphoner/render_core.py -Tag fire_walk_render -ScriptArgs walk
py -3 art/fire_siphoner/compose_core.py walk
```

The alert action is appended by `build_alert.py`; render and compose it with `-ScriptArgs alert` and `compose_core.py alert`. Its movie follows both parity-specific Fire Thrower alert tables, 288 and 124 updates at 40 fps.

The melee action is appended by `build_melee.py`; render and compose it with `-ScriptArgs melee` and `compose_core.py melee`. The two-pass movie follows the melee table at 3 updates per phase. The carrier also uses this action to strike buildings at 4 updates per phase.

The three deaths are appended by `build_deaths.py`, then reviewed with `render_deaths.py` and `compose_deaths.py`. The copied siphon follows the held grip through phase 4, falls to the ground by phase 12, and replaces the held prop for these review renders. The arrow is drawn at the Hoplite B2 size the author prefers, 14 mm thick with 0.58 m showing
(`fs_look.b2_arrow`, which `render_deaths.py` and an in-game atlas call; the arrow built into the .blend is 1 m
long and 44 mm thick). The one death MP4 plays all three exact 249-update carrier blocks at 40 fps.

## Weapon examination fidget — 2026-10-02

The author requests an occasional idle examining the siphon. Separate preview:
[idle_candidate/inspection_r1/README.md](idle_candidate/inspection_r1/README.md).
He looks down, gently lifts/turns it with both hands on the grips, then returns
to the current point-down carry. All current model data and 351 source actions
are preserved. New body/prop pair only; 481 saved quarter-frame checks passed.
This is an animation preview awaiting author review, with no game installation.
