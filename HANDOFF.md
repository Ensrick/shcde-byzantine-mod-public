# Hand-off to Sol (Codex), 2026-09-26 afternoon

> **Historical snapshot (2026-09-26 hand-off).** The review mode, ownership and queues below were overtaken: reviews happen in 3D before any sprite render (art/ART_PROCESS.md), ownership is in OWNERS.md, and [TRACKING.md](TRACKING.md) lists the live records; [CONVENTIONS.md](CONVENTIONS.md) has the current rules.

Claude hands the Byzantine mod back to Sol. All of Claude's agents are stopped. Nothing is pushed:
the repo is local only.

**Where things stand.** Every animation on the author's list of 2026-09-26 is built and committed,
and each one was sent to the author as it finished. **None has had his review yet.** He now reviews
**in the game** through the preview plugin. In his words: "What matters is how these look in-game
after all." Wait for his feedback, then fix one item at a time and ping him for review after each.

## Read first

| File | What it holds |
|---|---|
| `DESIGN.md` | Author-confirmed decisions only (never write your own ideas there) |
| `art/ANIMATION_TRACKER.md` | Every unit's animations: status, commit and what's missing |
| `art/NIGHT_SHIFT.md` | The author's directions of 2026-09-26 quoted in full, the working rules, the quality bar, and the progress log |
| `art/preview/README.md` | The in-game preview: what's installed, how to see each state, the editor buttons, rollback |
| `art/hoplite/CARRIER_*.md` | Each carrier unit's animation slots, phases, facings, tables and timing |
| `art/ANIMATION_PLAYBOOK.md`, `art/GEAR_AND_OUTFITS.md` | Animation method and the gear or outfit kit |

## Rules the author set (still in force)

- **Do only what he directs, one animation at a time, and ping him for review after each.** On
  2026-09-26 he said "You kinda went too far, and did too much without direction ... You also wasted
  a lot of time doing things that aren't necessary."
- **No sprites yet**, except the throwaway in-game preview. **No team colour yet.**
- **No Firefly assets** in the repo or in anything shipped. The Expansion mod
  (`../ranger-sprite-prototype`) was this mod's starting point: **reuse its code freely**, but never
  its Firefly-derived art or audio.
- **Never launch the game.** The author launches it. Run Blender headless only
  (`--background -t 2 --factory-startup`) at below-normal priority. No recursive deletes. Local repo:
  never push.
- **DESIGN.md holds confirmed decisions only.** Record a new decision the moment he makes it.

## Units: what's built (all waiting for review)

| Unit (carrier) | Built | Where |
|---|---|---|
| Hoplite (Pikeman) | All nine fixes from his review:<br>- pinky<br>- walk elbow<br>- melee at 3 heights<br>- dig and fill<br>- alert idle<br>- standing rest (replaces the sit; the sit is kept as `b3/sit_spare.json`)<br>- cheer<br>- deaths<br>- jog, plus a more upright second version | `art/hoplite/actions/` (`b3_*.py`, `b3/`, `review/b3_*`) |
| Vanguard (Bedouin Skirmisher) | - javelin throw<br>- sword thrust and swing, rebuilt as whole-body blows<br>- walk, run and idle in both kits (javelin ready, sword)<br>- deaths<br>- ladder climb, fall and dig (shared motions) | `art/vanguard/`, `art/shared_motions/` |
| Sentinel (Archer) | - shot at level, up and down (redone B3)<br>- axe stab and swing (rebuilt)<br>- walk and run<br>- idles<br>- standing rest<br>- cheer<br>- deaths and ladder fall<br>- ladder climb and dig (shared) | `art/sentinel/`, `art/sentinel/b3/`, `art/shared_motions/` |
| Varangian (Swordsman) | - three loadouts: Danish axe with the shield on his back; sword and shield; one-handed axe and shield<br>- two attacks each (B3)<br>- walk, idle, cheer and deaths for each loadout | `art/varangian/b3/` (attacks), `art/varangian/` (other states) |
| Fire Siphoner (Fire Thrower) | - brass siphon<br>- rest<br>- aim (levelled)<br>- walk<br>- alert idle<br>- melee<br>- deaths | `art/fire_siphoner/` |
| Border Rider (Horse Archer) | - mounted walk and gallop, with the slung spear on pendulum physics<br>- standing shot and shot while riding<br>- spear melee<br>- idle<br>- deaths | `art/border_rider/` |
| Cataphract (Knight) | Horse only (walk, canter, gallop, idle); no rider yet (the author asked only for the horse) | `art/horse/` (Quaternius CC0, `SOURCES.md`) |
| Placeholder outfits, all units | Fitted steel and brass lamellar, and the rest | `art/outfits/` |
| Icon Bearer, Lord | Not started (not on the list) | |

Each item has a contact sheet and an MP4 at game timing in its `review/` folder.

## The author's open decisions (raised in review notes, not yet answered)

1. **Hoplite alert glance.** The game plays the Pikeman's idle at 40 frames a second, so the glance
   takes under half a second. Either our code slows the idle, or the glance moves into the rest.
2. **Hoplite jog.** The trailing leg still kicks up high. Fixing it needs a slower jog clip or
   hand-keyed legs. The Pikeman also has no run slots, so the jog needs our code.
3. **Dig.** From the front, the shield on his back reads as a dome.
4. **Vanguard.** He carries the javelin sloping down across his body.
5. **Sentinel.** Sol's bow is short (0.96 m), which gives a deep V at full draw.
6. **Mounted riders.** They read about 20% taller than the game's Horse Archer rider.
7. **Cataphract.** The rider isn't started. The lance variant is still open in DESIGN.md.
8. **Vanguard javelin count** (3 / 2 / 1 / 0). This is a render-time variant, and our code has to pick
   it: the Skirmisher only has "ready" and "reloading".

## In-game preview (`runtime/preview/`)

- **What it is.** A BepInEx plugin, `ByzantinePreview`, for SHCDE-SE 2.10.4.
  - It hooks `SpriteMapping.SetBodySprite` after the stock code and swaps in our frame for the
    carrier's sprite file. Every Pikeman shows as the Hoplite, every Bedouin Skirmisher as the
    Vanguard, and so on.
  - Any slot without our frame stays stock. Only the pictures change.
  - Config: `BepInEx\config\ByzantinePreview.cfg`, with a master switch and one switch per unit.
- **Installed now:**
  - Hoplite: every state (B3).
  - Vanguard: everything except dig, ladder and fall.
  - Fire Siphoner: everything.
  - Sentinel: Sol's states and the B3 shot at all three heights (c9af584); the ladder and dig are
    still stock.
- **Map Editor buttons (0.1.3).** Open any troop tab and use the "- Preview" toggle above the
  construction strip. The panel above it has one button per installed unit; each arms the editor's
  own tool for the stock unit.
- **Hotkeys.** `Scripts/init.lua` F9/F10/F11 hotkeys exist but never ran: the SE registered the
  script, but no Lua state loaded for the map. This isn't debugged, and the author prefers the
  buttons.
- **Install, then undo (from the repo root; the game must be closed):**

      pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install.ps1
      pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\rollback.ps1

  Install builds with 0 warnings, runs the offline checks, backs up the previous install, copies
  with SHA-256 checks, and confirms no other plugin or config file changed.
- **Adding a unit.** `tools/render_unit_sprites.py` plus a `tools/unit_<name>.py` config renders the
  carrier's slot layout. `tools/make_button_icons.py` makes the editor button picture. Then run
  install.ps1. Preview frames stay in `out/` (git-ignored).
- **Remaining queue:**
  1. Shared ladder and dig for the Sentinel and the Vanguard (see below)
  2. Varangian (Danish-axe loadout first)
  3. Border Rider (horse and rider are two layers)
  4. Cataphract (horse only)
- **Lessons.**
  - The offline checks can't catch runtime type errors. 0.1.1 fixed an `Enum.IsDefined(int)` call
    against the ushort GM enum that silently switched the whole preview off. Read `BepInEx\LogOutput.log`
    after each launch the author makes.
  - The author's first launch today quit 20 ms after Steam started, while Steam was still logging back
    in after a network outage. It was not the preview. The only crash dump is the same first-chance
    exception the working 2026-09-25 session also produced.

## Preview agent's last state (14:26)

- **Last install:** the Sentinel's B3 shot, commit c9af584. Build 0 warnings, 48 checks pass, other
  files unchanged. All 328 shot frames: the level draw (256-319), then aim and release at level
  (320-327, 384-447), up (448-479, 480-543) and down (544-575, 576-639).
  - `build_shot.py` saves no poses, so the renderer re-runs its solve exactly as its `main()` does.
  - Each frame is drawn the way the builder's own `show()` does, with the string rebuilt through the
    nock.
- **Next step: the shared motions.** Still stock:
  - Sentinel: ladder climb (888-983), dig and fill (1048-1175).
  - Vanguard: ladder (888-983), fall (2364-2427), dig (768-887).

  `sm_ladder` and `sm_dig` in `art/shared_motions/` build on the outfit blends with a stowed kit and
  fall gear, so the preview needs its own wrapper for them. The fall frames go in the facing turned
  by 4 (see `art/shared_motions/` notes).
- **Other notes:**
  - The Archer's celebrate reads 643-690, 3 slots past the stock art. Our frames already sit where
    the game asks (phase p at 643 + 4(p - 1) + h, facing 2h + 1).
  - The Vanguard's thrown javelin is hidden from release phase 20, where the game spawns its own.
- **Uncommitted:** nothing of the preview's. All preview work is committed.

## Where the tools are

- **Hoplite:**
  - `art/hoplite/actions/b3_common.py`: the smooth-loop arm solve that stops elbow hops; reuse it for
    anything that holds a shaft.
  - `grip/power_grip_hand_local_b3.json`: the power grip with the pinky fix.
  - `b3/*.json`: the per-state data.
  - `README.md`: the B3 table with numbers.
- **Shared motions:** `art/shared_motions/` (`data/ladder.json`, `data/dig_sentinel.json`, builders).
- **Horse:** `art/horse/` (`Horse_Gaits.blend`, `horse_gaits.py`, `run_horse.ps1`, `README.md` with the
  carrier mapping, `SOURCES.md`).
- **Border Rider:** `art/border_rider/` (`build_actions.py`, `br_common.BOW_GRIP`, `data/`,
  `run_border_rider.ps1`).
- **Varangian B3 attacks:** `art/varangian/b3/` (`var_common.py`, `var_one_hand.py`, `README.md`).
- **Sentinel B3 shot:** `art/sentinel/b3/` (`build_shot.py` imports the Border Rider pose tools).
- **Your own blends:**
  - `art/vanguard/Vanguard_Actions.blend`
  - `art/fire_siphoner/Fire_Siphoner_Actions.blend`
  - `art/sentinel/Sentinel_Actions.blend`
  - `art/varangian/Varangian_Actions.blend`
  - outfits in `art/outfits/`
  - your night log: `art/night_shift_log_sol.md`

## Housekeeping

- `art/hoplite/CARRIER_KNIGHT.md` is untracked. It's the Knight carrier table, and it has a known
  error: death block B (states 112-116) is the one with the arrow. The author said to leave it until
  he says otherwise.
- `art/hoplite/actions/b3/jog.json.bak.v1` and the two jog `.bak.v1` review files are local backups
  of the first jog.
- A git worktree from 2026-09-25 is still registered at the Claude session scratchpad `b2rb`. Run
  `git worktree prune` when convenient; nothing needs deleting.
- Claude added a usage status line to the author's Claude Code settings
  (`~/.claude/statusline-usage.js`). It's harmless, and the author can keep or remove it.
