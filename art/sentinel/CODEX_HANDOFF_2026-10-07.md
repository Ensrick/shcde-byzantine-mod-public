# Sentinel: hand-off to Codex, 2026-10-07

**2026-10-07 playback correction:** the author rejected R67 melee as choppy,
sparse and apparently repeating vertical chops. R67 / 0.1.48 remains installed;
its earlier source-motion approvals do not approve that native playback.
[R68](game_ready_r68/README.md) is a dense 64-frame overhead / 88-frame horizontal
candidate at 40 fps, with complete recovery and a compiled-selector review trace.
Playback review is pending; no replacement installation has occurred. New
release checks reject reversed/sparse/accelerated actions and require explicit
playback approval plus full eight-facing/seven-pattern coverage.

## Current installed correction: R67 / 0.1.48

The author's in-game findings requested 15% smaller sprites, WALK at Crossbowman
pace, a visible second axe attack and axe kill cues. R67 is installed from
f033dc8b with 404 production, 794 runtime-fixture and 3,154 roster checks passing.
792 unrelated compiled methods were preserved. Follow
[game_ready_r67](game_ready_r67/README.md) and its installation receipt.
Both source motions retain earlier 3D approvals; native timing/readability and
live travel remain pending author review. Four supplied axe strike WAVs were
found and copied for listening; custom nonfatal strikes are not installed yet.
Dig/fill remains the stationary placeholder. No game was launched.

## Latest staged integration update

The author superseded the all-at-once hold: preview shields and team colors, then
install the approved actions with a stationary dig/fill placeholder. R63 finishes
and R65 deeper colors are approved; "Excellent, wire up what animations you can
now" authorizes R66. Follow [game_ready_r66](game_ready_r66/README.md) and its
receipts for current export/install status. R66 / 0.1.47 is now INSTALLED from
b69042fe, with all 401 offline checks passing. Author in-game acceptance is pending.
The final shared Hoplite dig remains
the only deferred motion. The original handoff below is historical.

## Historical handoff

The author is handing the Sentinel from Claude to Codex: "prepare a hand-off to ChatGPT Codex. It's usage
reset. Make sure it knows we're basically done and just need to wait for the Hoplite dig animation fix which
is blocking any unit model from completion which requires dig animations".

**The Sentinel is basically done.** Every required animation is approved in 3D except dig / fill. Dig / fill
waits on the shared Hoplite dig, which is not fixed yet; until it is, no unit that needs a dig animation can
be completed. The game export is deliberately on hold until the dig is done, then everything exports together.
There is nothing to start now.

Work rules (same as before): shared main checkout with other sessions' uncommitted work; stage and commit by
pathspec only, never `git add -A`; edit WORK_LOG.md / DESIGN.md / ISSUES.md row by row and commit them by the
blob method when others have changes there (CONVENTIONS.md section 1); run `tools/check_personal_paths.ps1
-Staged` with PowerShell 7 (`pwsh`) before each commit. Headless Blender only; never launch the game or
control the desktop; no install without the author's explicit go. The author directs in plain words; give a
2-3 sentence status with images or GIFs, show choices as a labelled picture (A / B / C), and keep internals
and numbers out of chat.

## Approved in 3D (receipts in CURRENT_REVIEW.json and APPROVALS.md)

| Animation | Approved version | Review / receipt |
|---|---|---|
| Walk (default movement, Crossbowman speed) | `Sentinel_Walk_R48`, **plus the R61 right-arm swing** (see export) | `review/walk_free_swing_r48/`, `review/belt_axe_rest_r61/arm_curve.json` |
| Sprint (future faster-speed add-on) | `Sentinel_Sprint_R45` | `review/sprint_smooth_swing_r45/` |
| Level shot (+ R29 recurve) | `Sentinel_Rear_Foot_Bow_R27` | `review/rear_foot_r27/` |
| Up shot / down shot | `Sentinel_Direct_Up_Bow_R31`, `Sentinel_Direct_Down_Bow_R31` | `review/direct_up_r31/`, `review/direct_down_r31/` |
| Alert idle / relaxed idle | `Sentinel_Alert_Idle_R38` / `_R39` | `review/alert_side_carry_r38/`, `review/alert_elbow_open_r39/` |
| Rest block (704-718) | reuses the R39 relaxed idle ("We already have a rest idle") | `CURRENT_REVIEW.json` rest_block_decision |
| Axe chop / horizontal swing (melee) | R51 / R53 | `review/axe_chop_r51/`, `review/axe_sweep_r53/` |
| Celebration (with the belt axe) | R54 fit2 | `review/celebrate_r54/`; belt axe shown in R59/R61 |
| Ladder climb, up only | R56, Hoplite three-limb method, bow in the right hand (replaces R55) | `review/ladder_hoplite_r56/` |
| Deaths: melee (axe + shield) and arrow (bow) | R57 | `review/deaths_r57/` |
| Belt axe in bow mode | R61: position C beside the quiver, head on the belt band | `review/belt_axe_rest_r61/` |

Not required (author): axe stab, ladder fall, climb down, a separate backward death; fire death is shared.

Kit rules the author set: the axe is 75% size (`review/belt_axe_r52/axe_scale.py`); melee holds axe and
shield; bow mode hangs the axe on the belt; R56 climbing carries the bow in the right hand; final dig kit is deferred. The belt axe is
hidden where it would clip (sprint, climb, dig) and in the deaths (melee: in hand; arrow: hidden).

## Blocked: dig / fill

The Sentinel dig / fill is the shared Hoplite dig with the Sentinel's kit. The Hoplite dig is not fixed:
see [../hoplite/CODEX_HANDOFF_2026-10-07.md](../hoplite/CODEX_HANDOFF_2026-10-07.md) and
`art/hoplite/actions/DIG_CURRENT.json`. Only its primed key pose v14 is approved; stroke v1 is rejected; the
installed game dig / fill is still the older B4. When the author approves a Hoplite dig motion:

1. Transfer it 1:1 (the Hoplite base rig has the Sentinel's exact rest; R56 and R57 did the same with
   Hoplite clips). Fingers are the Sentinel's stored fists.
2. Kit: shovel in both hands as the Hoplite holds it, bow hidden, belt axe hidden, round shield on the back,
   hip quiver as worn (check the shovel and arms against the bulkier cuirass, quiver and strap).
3. Fill = the dig played in reverse unless the author says otherwise.
4. Show it to the author; record the verdict in CURRENT_REVIEW / APPROVALS / ANIMATION_CHECKLIST.

## Export: on hold until the dig (author 2026-10-06)

"Ok, get the game export completed", then "No wait for the dig actually" (recorded in CURRENT_REVIEW.json
`export_hold`). After the dig, per ANIMATION_CHECKLIST.json `after_3d_approval`:

- **Walk arm:** bake the R61 outward swing of the right upper arm into the walk action:
  `review/belt_axe_rest_r61/arm_curve.json` (Fourier coefficients over the loop, 6-14 deg), applied by
  `abduct()` in `review/belt_axe_c_r58/r58.py` (rotation about the chest's forward axis at the shoulder).
- **Belt axe:** placed every frame from the cuirass anchor in `review/belt_axe_rest_r61/anchor_r61.json`
  (triangle found by undeformed coordinates), leaning outward about 0.45 m up the haft where the skirt or a
  leg would pass into it (`lean_swing` in `review/belt_axe_angle_r60/r60.py`; the R27 shot scene does it in
  `review/belt_axe_rest_r61/shot_r61.py`).
- **Deaths:** keep the scene's `Ground` plane as a holdout in the death renders (hides the strap and quiver
  pressed into the ground under the arrow corpse); blood pool in phase 24 only; 24 phases at 75 ms.
- **Native scenes:** the approved baseline is `D:/CodexArtReviews/sentinel_walk_free_swing_r48/
  Sentinel_Walk_Free_Swing_R48.blend`. It does **not** contain the approved down shot
  `Sentinel_Direct_Down_Bow_R31` (it has the superseded `Sentinel_Downward_Bow_R30`); take each action from
  its approved scene. The R61 belt axe was checked on the approved R31 down shot by appending it
  (`review/belt_axe_rest_r61/check_down_r31.json`: no contacts).
- Then carrier timing / facings, sprites and atlas; install only on the author's go.

## Where things are

- Ledgers: `CURRENT_REVIEW.json`, `ANIMATION_CHECKLIST.md` / `.json`, `APPROVALS.md`. History: the previous
  hand-off [HANDOFF_TO_CLAUDE_2026-10-05.md](HANDOFF_TO_CLAUDE_2026-10-05.md).
- Each review folder has a README (what, checks, reproduce) and the author's words; previews are on
  `D:/CodexArtReviews/sentinel_<round>/`.
- Belt-axe chain: R52 (carry and anchor) -> R58 (C) -> R59 (lower) -> R60 (skirt lean) -> R61 (head on the
  belt, approved). R61's `r61.py` runs R60's commands, which run R59's and R58's; each writes into its own
  folder.

## Technical notes

- Blender 4.4: `blender -b -t 2 --python-exit-code 1 --python <script> -- <command>`; the startup `uvicorn`
  addon traceback is harmless. Run each fit in a fresh process (a reused scene once gave a false clean).
- A rig with an action assigned overrides poses set by hand: clear `animation_data.action` before posing.
- A prop set with `matrix_world` on a parented object keeps that offset: reset its basis every frame.
- Pillow merges identical neighbouring GIF frames and rounds delays to 10 ms: collapse runs and diffuse
  the delays yourself.
- The Sentinel and Hoplite base rigs share rest bones (local bases transfer 1:1); the Vanguard review rigs
  share bones but not the rest pose (solve to rig-space matrices).

## Current vertical source replacement R69 (2026-10-07)

The author requested the updated Varangian vertical attack. R69 uses approved Varangian_R4_Deep_Overhead_Backswing, active frames 25-73 (1.6 seconds), on the protected Sentinel/current kit. Original fists and all mesh vertices are preserved; axe bit roll and round shield seat are fitted. Four native facings, deep red Chi-Rho, 85% size, full 64-frame/40 Hz preview: D:/CodexArtReviews/sentinel_axe_varangian_r69/sentinel_varangian_overhead_40fps.gif. See review/axe_varangian_r69/README.md and receipts. Pending author review; no installation. R53 horizontal retained. The frozen R68 package is historical: regenerate guard joins and freeze the new source before full export/release. Explicit Blender action-slot binding and saved-action-versus-export comparison prevent the static imported-action failure caught during pixel review.

## R70 requested in-game review supersedes R69 pending-review note

Author approved the shown R69 vertical and requested installation for live review. Current source/coverage/gates: game_ready_r70/README.md and INCIDENT.md. R70 restores all 40 original finger controls (the older helper missed ten weighted terminal bones), preserving approved body motion and protected R69. Full paired export uses 64/88 native phases and 16 guards each way, seven shields/eight facings. Preserve current installed 0.1.49 Garrison and Siphoner audio removal through the scoped committed installer. Live verdict remains pending; check R70 install_receipt.json for actual installed state. Dig/fill stays the authorized stationary placeholder.

R70 / 0.1.50 installed from 24c26a2c for requested in-game review. Complete dense axe pair, seven shields/eight facings; retained walking/85% scale/stats/axe kill cues. Live acceptance pending; actual shared dig transfer remains open. See game_ready_r70/install_receipt.json and INCIDENT.md.
