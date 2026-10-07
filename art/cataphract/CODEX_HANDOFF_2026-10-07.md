# Cataphract: hand-off to Codex, 2026-10-07

## Start here

The author is handing the Cataphract from Claude back to Codex: "prepare a hand-off to ChatGPT Codex. It's usage
reset. Make sure it knows you did well and everything up to this point works!"

**Everything the author has reviewed on the Cataphract up to this point works and is approved in 3D:** the resting
idle (R48), the walk (R52), the canter with a real headwind on the cape and plume (R54), the two-blow mace melee
(R55b), and the overhand-then-uppercut mace melee with the cape draping through the lean (R56f). Approving the
uppercut, the author said: "Excellent! That should cover all melee attacks with the mace and should transpose
nicely to the mameluk." There is no open correction. One delivery from the end of this session awaits the author's
look: **R55c** (below). It is R55b's approved motion with the cape re-solved by the accepted R56f recipe.

Nothing was exported or installed: no sprites, no game files, no runtime change. The game was never launched.

Work rules (as before): shared main checkout with other sessions' uncommitted work (deleted b3/lamellar previews,
an untracked `art/cataphract/.gitignore` and `README.md` are not Claude's); stage and commit by pathspec only,
never `git add -A`; run `pwsh -NoProfile -File tools/check_personal_paths.ps1 -Staged` before each commit. Headless
Blender only, through `art/varangian/gear/run_blender.ps1`; never launch the game or control the desktop; no
install without the author's explicit go. The author directs in plain words; reply in 2-3 sentences with GIFs or
images, keep solver numbers out of chat.

## Approved in 3D (receipts in APPROVALS.md and each review folder)

| Action | Approved version | Review folder | Commits |
|---|---|---|---|
| Resting idle (head lift, shake, return) | R48 | `review/lift_lower_shake_r48/` | 6811a58 |
| Walk, flexible cape and plume | R52 | `review/soft_cloth_r52/` | 09665182 |
| Canter, cape and plume in a headwind (R53 gait, rider, barding unchanged) | R54 | `review/canter_headwind_r54/` | 9beef3f7, approval c4145370 |
| Melee: two overhand mace blows landing in front of the horse | R55b | `review/mace_swing_r55/` | 0b9afc0a, approval bdac39ff |
| Melee alternative: R55b's overhand blow, then an underhand uppercut | R56e motion + R56f cape | `review/mace_uppercut_r56/` | ed53bda3, b49f7f5f; approvals 3e438b69, d58d1971 |

All shown with the mace, the small round white floral shield, the Black horse and steel armour (approved R43
appearance, `art/horse/kenchoo_coats/darker_black_r43/receipt.json`, scene SHA-256 `3e7e9516...e0db`). Every
melee frame (72 of 72) passes the right-arm guard and has 0 mace, hand or cape intersections with the rider,
helmet, shield, horse or lamellar (`full_*_checks.json` in each folder). The plume rests on the helmet dome
exactly as in the approved idle (7-18 triangle pairs beyond the root): that is resting contact, not new clipping.

**Awaiting the author's look:** R55c (`review/mace_swing_r55/`, commit d58d1971). Same arm motion as approved R55b.
The old R55b cape lifted 22 cm off the horse's rump as the rider turned (the same fault the author called
"rubbery or starched" on the uppercut); R55c keeps it on the rump. If the author accepts it, record it in
`mace_swing_r55/author_approval.json`, APPROVALS.md and the README status line.

## How the melee is built (so it can be extended)

No mounted-combat clip exists in the library, so both melee clips are keyed from the saddle in
[review/mace_uppercut_r56/melee.py](review/mace_uppercut_r56/melee.py) (R55's copy is the same with fewer features):

- Knight carrier timing: 18 phases x 4 = 72 frames at 40 fps, hits at frames 28 and 64. The horse plays its
  native `Idle` on the approved idle's 1.8 s clock.
- The right arm moves only through the guarded controls of `art/cataphract/candidates/right_arm_guard_r1`
  (Proximal, Hinge, Twist, End). For attacks the forearm roll and wrist use the AAOS normal ranges the author
  asked for ("there are two bones in the forearm..."): roll +/-80, wrist flexion/extension +/-70, side tilt
  radial 20 / ulnar 30. These are set in memory per run; the R43 scene file is unchanged.
- Each key gives a hand position and a mace direction; a multi-start Nelder-Mead solver finds the controls,
  then the controls are interpolated (periodic Catmull-Rom). Blow 1 in R56 copies R55b's approved control
  values plus a frame-34 key sampled from R55b's curve (`r55b_frame34.json`); re-solving it drifts.
- `stroke(plane, upper, fore, grip)`: `plane` is a yaw or `(yaw, roll)` (roll tilts the swing plane's bottom out
  to the right); `grip` is degrees off the forearm, an (R,F,U) mace direction, or `(g, tau)` (thumb side turned
  tau degrees from forward toward out). Torso keys are `(yaw, side lean, pitch, collarbone drop, pelvis roll)`;
  the pelvis roll counter-rotates the thighs so the legs stay put.
- Modes: `solve`, `capture` (cape/plume inputs), `review` (all 72 frames checked, renders), `probe`,
  `palm` (palm and thumb directions per key), `reach` (reachable mace directions). Arguments are comma
  separated by `run_blender.ps1`, so use `+` inside values: `frames=50+57+64`, `views=right+front`.
- Trap: `probe` without `checks=<file>` overwrites the committed `probe_checks.json`.

Cape and plume are not Blender cloth. The repo's own numpy solvers, [cape_pbd.py](review/mace_uppercut_r56/cape_pbd.py)
and [plume_chain.py](review/mace_uppercut_r56/plume_chain.py), read the `capture` output and loop exactly.
The R56f/R55c cape settings: `iters=20,wind_speed=1.5,flutter_period=12,cycles=14,friction=0.6,goal=0.003,
goal_frame=0,goal_rows=1,bend_compress=0.1,bend=0.05` (plus `margin=0.05` on R56). Each README's "Reproduce"
line gives the full command chain. Work files and renders: `D:/CodexScratch/shcde-byzantine-mod/cataphract/<round>/`.

## Lessons from this session (measured)

- Blender cloth wind and force fields push along face normals only, and pin weights of 0.04 or more all but cancel it (0.04: 1.7 deg of tilt, 0.16: none);
  that is why R53's cape barely moved. R54 replaced Blender cloth for the cape and plume.
- A cape goal that pulls toward the cape as carried by the chest makes it look starched whenever the rider
  leans: it pulls toward a board-like copy that tilts with the torso. Pull toward one fixed rest drape instead,
  weighted from 0 at the neckline to full at the hem, and let bending pairs fold (`bend_compress`).
- Underhand swings: keep the forearm roll on the supinated side. The pronated route turns the thumb (and the
  mace) inward at the bottom, into the horse. With roll held at 0 the mace points forward like a lance.
  R56e: the head trails down and back behind the fist, then the forearm rolls back as it comes up from under.
- The spine is short: a 35 deg spine lean moves the shoulder out only 5 cm. A real lean out of the saddle needs
  the pelvis roll.
- Run Blender in the foreground in chunks under 10 minutes: Claude Code's background-shell memory reaper killed
  a chained background run on 2026-10-05.

## Next steps (only on the author's direction)

1. R55c verdict (above).
2. Which melee ships: R55b (two overhand blows), R56f (overhand + uppercut), or both as variants.
3. **Barding from the Mameluke.** The Mameluke's front and hind barding are the same meshes as the Cataphract's,
   vertex for vertex. The Mameluke work (worktree `shcde-mameluke-design`, `art/mameluke/design_r51/`) makes the
   barding resting on the horse's top surfaces rigid and only the hanging parts cloth; `rigid_partition.py`'s
   `rigid_barding()` is written to be reused. Its tracker lists "Cataphract barding: same rigid-top rule + poll
   armour clip" as next after R51d, and the author asked: "I take it we can copy over the rigging when it's
   done?" Yes. After the port, re-solve the cape and plume on the new barding for the walk, canter and both
   melee clips and re-run their clip checks.
4. The author expects the mace melee method to transpose to the Mameluke (sabre and lance there, so the grip and
   weapon length need refitting; the arm keys and the attack profile carry over). That is the Mameluke owner's work.
5. Still open for the Cataphract: lance variant of the melee, other loadouts (teardrop shields, gold armour, other
   horse coats) on the approved motions, remaining actions on the current equipment (deaths, celebrate; the old b3 versions do not certify the current
   model),
   then sprites with the carrier timing and install only on the author's go.

This hand-off covers the Cataphract only. Claude's earlier hand-in from Codex is
[CLAUDE_HANDOFF_2026-10-05.md](CLAUDE_HANDOFF_2026-10-05.md).
