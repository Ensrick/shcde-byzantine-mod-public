# Lord hand-off to Codex: 2026-10-07

The author: **"prepare a hand-off to ChatGPT Codex. It's usage reset. Make sure to note the
aniamtions are good, and the model is good. It's new based on teh Varangian, however, the cloak
physics are not working."**

## Author verdicts (2026-10-07)

| Item | Verdict |
|---|---|
| **The model.** The Lord rebuilt on the Varangian: Lord helmet, gold cuirass, belt, armoured skirt, purple trousers, gold bracers and greaves, mace in the right hand with both hands centred on the handle, straighter posture, toes turned out, team colours matched to the stock Crusader Lord | **Good** |
| **The animations built so far.** Rest stance, armed walk, attack 1 overhead chop, attack 2 sweeping swing, death | **Good** |
| **The cloak's physics** | **Not working.** Open, see below |

Earlier direction carried here:
- DESIGN.md, "Lord built on the Varangian model": the Varangian's two-handed axe animations with the
  Lord's mace, no 3D scale-up (his sprites are rendered larger), the Lord pieces that behave,
  cloth built like the other units'.
- The full direction history, quoted round by round, is in
  [varangian_base/README.md](varangian_base/README.md).

## Start here

1. Read root `AGENTS.md`, `CLAUDE.md`, `art/AGENTS.md`, `art/reference_workflow/RUNBOOK.md` and
   `art/ART_PROCESS.md`. The author directs in plain words and wants short progress notes with a
   preview, no numbers.
2. Read [varangian_base/README.md](varangian_base/README.md) (rounds 1 to 9) and
   [varangian_base/CHECKLIST.md](varangian_base/CHECKLIST.md) (the eight animations the game's
   Lord uses, with state).
3. Everything older is archive only, never a base: `animation_review/` (R1 to R23 on the old
   Lord) and `rebuild/` (the 2026-10-05 rebuild).
   - Exception: `rebuild/render_review.py`, `rebuild/closeup.py` and `rebuild/package_review.py`
     are the review renderers still in use.

## Current scenes

All in `D:/CodexArtBackups/lord-varangian/`, outside Git.
- Each `cloaked_r9` scene needs its `blendcache_<name>` folder beside it: the baked cloth.
- `dressed/` holds the same scenes before the cloak.

| Action (CHECKLIST row) | Current scene | SHA-256 | Before the cloak (`dressed/`) |
|---|---|---|---|
| Rest stance (4) | `cloaked_r9/Lord_Alert_Idle.blend` | `2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7` | `c98064cb202ae0bc4c36b4a4be77a2e7fe1b827ceb9ebdf518c96b07958da452` |
| Armed walk (2) | `cloaked_r9/Lord_Walk.blend` | `c41f0733dd575f0219eaa89114f5d6d015146a406b7b23c7e2ad84110737e18e` | `918da392ece8d2c851ecd6823a4a785214ba4869d47e1bcdcad4ebec47cd2a22` |
| Attack 1, overhead chop (5) | `cloaked_r9/Lord_Overhead.blend` | `cf76f8df812a3c56f2146c65620094ba337f223a4bde2b7a72668da5fc47595e` | `2c087c009a8e9fc6b3e70ced0939978980b7b2c1de4be1662ee831720727981b` |
| Attack 2, sweeping swing (6) | `cloaked_r9/Lord_Horizontal.blend` | `b17752f73dde18d6cc7cd38fa8c561bdb5cb0b4b03baf61ee5166d585aedd916` | `2e1e325a2da668b624b6d4fa4b664aa25c5a7e581b74aa4baf8a3441288eb954` |
| Death (8) | `cloaked_r9/Lord_Melee_Death.blend` | `f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9` | `f51d176ede8dd6bb8b23d1c9e8e332f14a207f3860900cf30c664bfd5c21df7d` |

The same folder also holds:
- spares the game's Lord never plays: `Lord_Sprint`, `Lord_Cheer`, `Lord_Arrow_Death`,
  `Lord_Relaxed_Idle`;
- the round-1 mace-only copies (`Lord_*.blend`);
- review media (`review_r9/`, `lord_reel_r9_cloth.gif`, `team_colour/`).

The author's copies of the previews are in Downloads, folder `lord_varangian`.

## How the scenes are made

All Blender 4.4, headless. The approved Varangian scenes in `art/varangian/review/` are only read.

1. `varangian_base/mace_on_varangian.py`: approved Danish-axe scene to `Lord_<action>.blend`.
   - The R20 mace from the Lord asset library (`D:/CodexArtBackups/lord-rebuild/Lord_Assets_Rest.blend`),
     scaled 1/1.11242, is parented to the hidden but still animated axe, so it stays in his right
     hand through every approved motion.
   - His hands sit centred on the handle, placed from the first frame (his rest stance). The
     grip slides through the hands only where they travel further than the shorter mace allows.
2. `varangian_base/dress_lord.py`: to `dressed/<same>.blend`.
   - Swaps in the Lord helmet, cuirass, belt, cushion and skirt; purple trousers (55% value);
     gold bracers and greaves; hides the shield.
   - Turns the feet out 12 degrees and straightens the posture (hips raised, legs re-solved to
     the same ankles, head lifted 8 degrees; not in the death).
3. `varangian_base/cloak_lord.py`: to `cloaked_r9/<same>.blend`. The cloak; bakes the cloth to disk.

Previews:
- `rebuild/render_review.py` (team parts in the game's red via
  `varangian_base/game_team_tint.py`), `rebuild/closeup.py`, `varangian_base/reel.py`.
- Team colours: `varangian_base/team_preview.py`, then `team_board.py`.

## Open work

### 1. The cloak's physics (author: not working)

What exists (`cloak_lord.py`, round 9):
- The Varangian's short back panel is replaced by a new full-length cloak (49 x 44 grid), from
  under his shoulder drape to mid-calf.
- Blender native cloth: sewn along the neckline only, colliding with the actual animated body,
  40-frame settle before each action.
- Flat-fabric rest shape, cut fuller with folds deepening to 8 cm at the hem, 0.004 kg per vertex.
- Per-action wind: walk headwind 14, rest breeze 3, attacks 5, death none.

What was tried and what the author said:

| Round | Cloak | Author |
|---|---|---|
| 7 | Built as a curved shell, R85W settings unchanged | "The cloak does need cloth physics though" |
| 8 | Flat rest shape, softer bend and damping | "The cloak is still stiff" |
| 9 | Fuller cut with folds, realistic weight, wind | "the cloak physics are not working" |

Measured facts:
- Blender's cloth mass is per vertex. R85W's 0.3 on this grid made a cloak of several hundred
  kilograms.
- Blender wind pushes along face normals only. A panel edge-on to the wind does not move.
- The walk cycles in place, so the cloak gets no trailing from forward travel; only body motion
  and wind move it.
- In the death the folds stand up in stiff ridges over his body once he lies on his front. Tried
  3 cm folds there: still ridges.
- Hidden objects must never collide. A parked, hidden copy of the shoulder drape once held the
  cloak up in the death; `cloak_lord.py` now disables collision on hidden objects.

Working capes in this repo:
- Cataphract `art/cataphract/review/canter_headwind_r54/cape_pbd.py`: the repo's own numpy
  position-based cape, 3D-APPROVED R54 ("That's good, I like it.").
- Icon Bearer R85W native cloth: accepted ("this actually looks good"), see
  `art/icon_bearer/review/free_cape_r85/README.md`.

Keep the author's verdicts above: change only the cloak.

### 2. Animations still to build (CHECKLIST.md)

- Calm walk: mace carried at rest in one hand.
- Greeting troops.
- The building-inspection gesture. His rest stance is that block's held first pose and is done.
- Attack 3, diagonal chop: no Varangian source.
- Two reserved attack poses: fill with a guard pose.

The game's Lord plays no run, cheer or separate arrow death.

### 3. Production (only after the author's go)

- 8 facings and the native slot map (`art/hoplite/CARRIER_LORD.md`,
  `ANIMATION_REQUIREMENTS_2026-10-02.md`).
- Sprites rendered larger than the Varangian's (x1.11242 px per metre).
- A team-mask pass, team parts as neutral grey (linear 0.84 matched the stock Lord's team-part
  brightness, 0.486).
- No export, install or game launch without the author's explicit go.

## Rig facts that cost time

- The Danish scenes carry the Varangian's anatomical guard:
  - `VG_ANAT_*` helper bones;
  - limit constraints on the limbs;
  - hands and feet copy "end driver" bones;
  - thigh, calf and upper arm are parented through helper bones
    (pelvis > LEG_Proximal > thigh > LEG_Hinge > calf).
- Pose edits must go through that chain or mute the guard on the bones they bake (as the
  posture and toe-out bakes do).
- 30 bones there are in Euler mode; quaternion keys do nothing on them.

## Conventions

- Local git only, never push this repo.
- Stage by pathspec; never `git add -A`. Other sessions' uncommitted work is in the checkout.
- Shared ledgers (WORK_LOG, DESIGN, OWNERS, ISSUES): build the staged blob from HEAD plus your
  own row.
- Run `pwsh -NoProfile -File tools/check_personal_paths.ps1 -Staged` before each commit.
- Stock game sprites hold Firefly pixels: review images that show them stay local and are never
  committed or shipped.
- Heavy scenes stay on D:.
