# Icon Bearer: hand-off to Codex, 2026-10-07

## Start here

The author is handing the Icon Bearer from Claude to Codex ("prepare a hand-off to ChatGPT Codex"). Work in the
shared main checkout; other sessions keep uncommitted work in it. Stage and commit by pathspec only, never
`git add -A`; edit the shared ledgers (DESIGN.md, ISSUES.md, CREDITS.md) row by row and commit them by the blob
method when others have uncommitted changes there (CONVENTIONS.md section 1). Headless Blender only; do not launch
the game or control the desktop. The author directs in plain words; give results and previews (GIF/PNG), 2-3
sentences, no numbers or internals in chat.

Read root `AGENTS.md`, `art/AGENTS.md`, `art/ART_PROCESS.md`, then this unit's
[ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md) (machine-readable `.json`) and [APPROVALS.md](APPROVALS.md).

## State at hand-off

**Every Icon Bearer animation is author-approved in 3D, and the sprite atlas is INSTALLED (art only, 2026-10-07
01:47). The author's in-game check is pending.** Nothing else is open in the art except the two attacks' route.

| Action | Version | Scene (D:, read only) | SHA-256 (prefix) |
|---|---|---|---|
| Walk | R86 | `D:/CodexArtReviews/icon_bearer_walk_r86/icon_bearer_walk_r86_LOCAL.blend` | 9be13287 |
| Run (sprint, lean, standard tipped) | R88 | `icon_bearer_run_r88/..._LOCAL.blend` | fc83c15a |
| Idle (both idle states; also the heal slots) | R89 | `icon_bearer_idle_r89/..._LOCAL.blend` | c4e97791 |
| Attack 1: stepping thrust | R94 | `icon_bearer_thrust_r94/..._LOCAL.blend` | 8cfbf0e3 |
| Attack 2: horizontal cut | R82 + R84D + R85W | `icon_bearer_cape_r85w/..._LOCAL.blend` | 8bd16e62 |
| Arrow death | R90d | `icon_bearer_death_arrow_r90d/..._LOCAL.blend` | b8074156 |
| Melee death | R91 | `icon_bearer_death_melee_r91/..._LOCAL.blend` | fdb63853 |
| Disease death (slot 113) | R91 without blood | same as melee | |

Full hashes, author quotes and review folders: `ANIMATION_CHECKLIST.json`. Each scene folder keeps its
`blendcache_*` (native cloth) beside it; never move a scene without its cache. Not needed (author): a third attack,
the blessing ("He has an aura he's not healing like the healer"), a ladder fall. The fire death is shared.

## Installed atlas (ISSUES.md I-04)

- `runtime/preview/tools/unit_icon_bearer_final.py` renders the approved scenes through
  `render_identity_sprites.py`, one process per scene (`ICON_BEARER_SCENE` = walk, run, idle, arrow, melee). The
  scenes are reached through the junction `art/icon_bearer/final_scenes -> D:/CodexArtReviews` (local
  `.git/info/exclude` entry; recreate it on another machine). Every rendered mesh is frozen per sample under the
  turntable, because the cloth caches and death items are world space. The eagle print's frozen copy keeps only the
  faces that show the eagle, or the mask pass would black out the banner's team field.
- Team colour: team cloth darkened (linear albedo x0.374) and packed at mask 1.0 with
  `build_identity.ps1 -TeamColour -TeamMaskStrength 1.0` (the parameter was added on 2026-10-06; default 0.76
  unchanged). This puts the team cloth in the stock troops' range (red/blue/yellow/green/black medians 30/55/90/75/49
  vs the stock Bedouin healer 34/54/87/73/50; `review/tools/team_luma_r96.py`). Author: "Yeah, I think that's good."
- Slots on `body_bedouin_healer`, 1600 frames, complete: walk 0-127+x, heal 384-639 (the idle), idle 640-895, arrow
  death 896-1087, melee death 1088-1279, disease 1280-1471, run 1472-1599+x.
- Installed with `runtime/units/install_unit_art.ps1 -Unit IconBearer` (game closed). Backup and rollback:
  `runtime/units/backups/20261007-014726-unit-art`, `runtime/units/rollback_unit_art.ps1`.
- `runtime/units/installed.json` was rewritten by the installer but NOT committed: the working copy also carries
  other sessions' uncommitted install records (0.1.34 -> 0.1.45). Leave it to its owner.
- Reproduce: `ICON_BEARER_SCENE=<scene> blender -b --python runtime/preview/tools/render_identity_sprites.py -- --unit
  icon_bearer_final --out <abs path>/runtime/preview/out/icon_bearer_final --blocks <blocks>` (use an ABSOLUTE --out:
  a relative one was written to `C:\runtime\...`; that stray smoke folder, `C:\runtime\preview\out\
  icon_bearer_final_smoke`, can be removed), then the build_identity line above. About 25 min render, 10 min pack.

## Open items

1. **In-game check (author).** Expect only game-scale issues: readability, colour under game light, timing.
2. **I-05, the two attacks.** The healer carrier has no melee states, so the thrust and cut need a runtime route
   (private slot banks plus a ByzantineUnits route, as the Fire Siphoner's private banks) before they can be rendered
   into the atlas; the heal state already shows the idle. Owner: the ByzantineUnits implementation owner.
3. **I-06, run travel.** The sprint's stride against the game's run travel, as the Hoplite run.
4. I-02 (aura, costs, stats) is gameplay, unchanged.

## Lessons from this unit (also in memory and the review READMEs)

- Show team colours on the 3D model in all eight player colours, measured against stock troops, BEFORE any sprite
  export (author: "I should've viewed the colors on his 3D model first"). Native masks are full strength; stock
  team base luma is about 90-130 (native frames: `ranger-sprite-prototype/output/color-detail-review/native-military`).
- When re-simulating an approved action in another scene, compare the weapon-in-hand mount with the approved scene
  (R93 lost R61's grip; the author: "I thought we had a straighter thrust?"). Thrusts put the blade nearly in line
  with the forearm; the wrist may tilt far forward (author-directed beyond the 30 degree norm).
- Padded sleeves and the scabbard must be cape colliders for arm-forward actions (R92 cape went through the sleeve).
- Death items: rigid bodies released from rest, gravity only, corpse colliders without the arms, a box floor for
  cloth; cap the neck so the head does not lead into the ground (R91, "Excellent!").

Tools: `review/tools/build_walk_r86.py`, `build_idle_r89.py`, `build_death_r90.py`, `bake_walk_cloth_r86.py`,
`render_walk_r86.py`, `compose_walk_r86.py`, `audit_walk_r86.py`; review notes under `review/*/README.md`.
