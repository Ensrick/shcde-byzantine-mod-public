# Night shift, 2026-09-26

> **Historical snapshot (night of 2026-09-26).** Not active. Its rules, owners and queues are superseded; [TRACKING.md](TRACKING.md) lists the live records; [CONVENTIONS.md](CONVENTIONS.md) has the current rules.

**Status: ACTIVE for Claude's evening agents** (2026-09-26, from 18:40): cavalry builds the
Cataphract in `art/cataphract/`, hoplite-actions the Icon Bearer in `art/icon_bearer/`, and
carrier-measure renders their preview atlases (new files only; Sol owns the existing
`runtime/preview/` files). Sol works in parallel on the Hoplite separation route, the Barracks
structure and the Border Rider (see `HANDOFF.md`). If this line ever says **HOLD**, finish only the file write you are in the middle
of, commit nothing more, report to the lead and stop. **Claude agents:** the file
`art/HANDOFF_TO_SOL.flag` means the same as HOLD (Claude's usage is nearly used up and Sol takes
over your row); check for it before every new item.

Every agent reads this file first and re-reads it before starting each new item. It holds the
author's directions for tonight, quoted, and the rules. **Do only what is listed.** No extra stages,
no extra review pages, no work for units or states that are not on your list. The author's words
tonight: "You kinda went too far, and did too much without direction ... You also wasted a lot of
time doing things that aren't necessary." and "I wanted you to complete them one at a time, and ping
me for review."

## Who owns what

| Agent | Writes only in | Work |
|---|---|---|
| **Evening, 2026-09-26 (from 18:40)** | | |
| cavalry (Claude) | `art/cataphract/b3/` (not `melee/`, `deaths/`) | Cataphract walk, gallop, idle, celebrate |
| cataphract-helper (Claude) | `art/cataphract/b3/melee/`, `art/cataphract/b3/deaths/` | Cataphract melee (mace and lance families) and deaths A/B |
| hoplite-actions (Claude) | `art/icon_bearer/` (not `deaths/`) | Icon Bearer walk, run, idle, blessing (done) |
| icon-helper (Claude) | `art/icon_bearer/deaths/` | Icon Bearer deaths |
| carrier-measure (Claude) | new files only: `runtime/preview/tools/unit_*.py`, `runtime/preview/INTEGRATION_CLAUDE_UNITS.md`, git-ignored `runtime/preview/out/identity_units/` | Preview atlases for the Varangian, Cataphract and Icon Bearer; Sol owns the existing `runtime/preview/` files |
| units-runtime (Claude) | `runtime/units/` (new, separate plugin `ByzantineUnits`) | Exact-identity editor buttons and private art for Claude's six units; reads `runtime/preview/` only, never edits it |
| voices (Claude) | `art/voices/` (7 troop sheets + README; not LORD.md), `art/varangian/audio/` | Greek drafts of every voice line for the 7 non-Hoplite units; staging the author's Varangian recordings as WAV masters |
| release (Claude) | `tools/release/` (new); public builds-only repo `Ensrick/shcde-byzantine-mod-builds` | Tester dev build v0.1.0-dev.1 of all three plugins; the source repo stays private and local |
| **Night, 2026-09-26 (finished)** | | |
| hoplite-actions (Claude) | `art/hoplite/actions/` | Hoplite revisions |
| cavalry (Claude) | `art/horse/`, `art/border_rider/`, `art/sentinel/b3/` | Horse for the Cataphract and Border Rider, then the Border Rider; then the Border Rider bow fixes; then the Sentinel's shot redone in `art/sentinel/b3/` (Sol's first pass stays) |
| carrier-measure (Claude) | `art/preview/`, `runtime/preview/` | In-game preview of the animations |
| Sol (Codex) | `art/outfits/`, `art/vanguard/`, `art/sentinel/`, `art/fire_siphoner/` | 1. Placeholder wearables (armour, helmets, gloves, clothes) for every unit and one lineup render. 2. Vanguard, 3. Fire Siphoner, 4. Sentinel: props and the animations listed below, one at a time. Then the Fire Siphoner aim fix (Lead's review notes) and stop |
| Sol, sixth list (from 07:05) | `art/vanguard/`, `art/sentinel/` (not `b3/`) | Rebuild the Vanguard's sword thrust + swing and the Sentinel's axe stab + swing to the whole-body standard of art/varangian/b3/; Sentinel celebrate; Sentinel standing rest |
| Sol, fifth list (from 06:05, done 06:58: Sentinel bow carry 153a561; Varangian walk e7e2dc0, idle 6d32283, celebrate d31b680, deaths 4147946) | `art/sentinel/` (not `b3/`), `art/varangian/` (not `b3/`) | 1. Sentinel walk and run with the bow carried low at the side; 2. Varangian walk, idle, celebrate and deaths for all three loadouts, using the b3 props |
| Sol, fourth list (from 05:40, done 05:58: walk 59bd678, run d6f8afe, idles 023fcea, deaths + fall 1f416f0) | `art/sentinel/` (not `art/sentinel/b3/`) | The Sentinel's core states on the Archer carrier, one at a time: 1. walk, 2. run, 3. the two idles (ending side-on for the b3 shot), 4. deaths and the fall |
| Sol, third list (from 05:10, done 05:33: walk e3b3254, alert idle d66d2ba, melee bcd47b6, deaths b99b3ee) | `art/fire_siphoner/` | The Fire Siphoner's remaining core states on the Fire Thrower carrier, one at a time: 1. walk, 2. alert idle (phases 1-16), 3. melee, 4. deaths |
| Sol, second list (from 04:40, done 05:02) | `art/vanguard/` | The Vanguard's remaining core states on the Skirmisher carrier, one at a time: 1. walk (both kits), 2. run (both kits), 3. idle (both kits), 4. the three deaths |
| hoplite-actions (Claude), third task from 06:12 | `art/shared_motions/` | Ladder climb (up, down, fall) built once and rendered for the Vanguard and the Sentinel in their kits; dig and fill recycled from the Hoplite B3 dig for both |
| hoplite-actions (Claude), second task from 04:15 | `art/varangian/b3/` | 5. Varangian: Sol finished a first pass (8fe3ed9) before the move; hoplite-actions redoes the Danish axe loadout properly in `art/varangian/b3/` and checks Sol's other two |

Only the lead (Claude) edits `DESIGN.md`, `art/ANIMATION_TRACKER.md` and this file. Sol logs its
progress in `art/night_shift_log_sol.md`. If Claude's usage runs low, the lead hands the Claude rows
to Sol with their progress noted in the "Progress" section at the end of this file.

## Rules

- **Blender 4.4, headless only:** `--background -t 2 --factory-startup`, started with Start-Process and
  `$p.PriorityClass = 'BelowNormal'`, `BLENDER_USER_RESOURCES` pointed at your own scratch folder. One
  Blender process at a time per agent (from 07:50 carrier-measure may run up to 3 for the preview
  renders). No GUI, no desktop control.
- **Never launch the game**, not even `test-headless.ps1`.
- **No recursive deletes**, ever. Never delete or overwrite another agent's files. To replace one of
  your own files, rename the old one to `.bak.v<n>` first.
- Shared tools and the base body are **read-only**. Copy what you need into your folder. Never edit
  Sol's approved files (anything under `art/shared_humanoid/` outside `candidates/`, and `art/hoplite/`
  outside `actions/`).
- **Commits:** only your own paths, `git commit -F <msgfile> -- <paths>`. Give the message file a
  unique name in your own scratch folder (the session scratchpad is shared). Claude agents end every
  message with the two lines below; Sol uses its own convention.

      Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
      Claude-Session: https://claude.ai/code/session_01T5PDvgudfe8rF7vBreYeai

  Run `git log -1` afterwards to check it was your commit. The repo is local only: never push.
- **The author is asleep until about noon and can't answer questions.** Where something is unclear,
  make the reasonable choice, note it in your report, and keep going.
- **Firefly:** nothing made from Firefly's files (sprites, sheets, crops) ever goes in the repo. Scratch
  only.
- **No team colour work. No sprites.** The one exception is carrier-measure's throwaway preview
  sprites for in-game review.
- **Review output per animation:** one contact sheet PNG (key phases from the game camera at facings
  1 and 3, plus a three-quarter view) and one MP4 at game timing. Add a hand close-up only when the
  animation uses a new grip. Nothing more elaborate.
- **Quality bar (from the author's reviews):**
  - whole-body motion, never one joint moving on a still body;
  - no instant cuts: in-betweens and easing;
  - no jitter or wiggle in elbows or props;
  - fingers wrapped round what they hold, with no stray pinky;
  - wrist straight, with the angle carried from the elbow and the knuckle row parallel to a held shaft;
  - no face or body clipping into the shield.
- **Placeholder look:** like the Hoplite's current look. Keep it simple and readable at sprite size
  (57.37 px per metre, tiny sprites). Make small props slightly oversized where they would vanish;
  the author says the arrow "will have to be fairly thick and large to be seen in-game".

## Shared resources (read-only)

- Base body: `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`,
  `attachment_frames_uniform.json` and `gear_frames_uniform.json` (README in that folder). Uniform
  scale, with the standing pose as rest.
- Grip for shafts: `art/shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json`,
  `solve_grip.py` and `art/tools/grip_enclosure.py`. hoplite-actions is fixing the extended pinky
  tonight; use its fix once it is committed.
- Gear kit (sockets, nudges, loadouts): `art/GEAR_AND_OUTFITS.md`, `art/tools/gear_kit.py`,
  `attachment_nudge.py`, `body_charts.py`. Labelled body charts: `art/shared_humanoid/review/charts/`.
- Animation method and tested helpers: `art/ANIMATION_PLAYBOOK.md` and `art/tools/anim_cookbook.py`
  (`retarget_action`, `layered_rotation`, `bake_to_action` and more). Use the world-space retarget,
  never a local-rotation copy.
- Motion sources: Quaternius UAL1 and UAL2 (CC0) in `art/shared_humanoid/assets/`.
- Carrier slot tables: `art/hoplite/CARRIER_*.md` (states, slots, phases, facings, delays). Each unit
  runs on a stock unit's logic, and its animations fill that unit's slots.
- Worked example of the whole pipeline: `art/hoplite/actions/` (`run_b2.ps1`, `b2_common.py`, README).

## Reporting

After each finished item, send the lead a message with:
- what you made and the commit hash;
- the paths of the contact sheet and the MP4;
- validation numbers;
- anything you are unsure of.

Then carry on with your next item unless the lead replies with a correction. When your list is done,
report and stop.

## Lead's review notes (read these before your next item)

- **Sol, outfits (3881262), 03:10:** the lamellar coats (Vanguard, Cataphract, Varangian, Fire
  Siphoner) read as puffed-up balloons round the chest at sprite size, ending at the ribs. Rebuild
  them as fitted coats that follow the torso closely (no more than a few centimetres off the tunic),
  covering the chest and belly down to the hips or upper thighs, with shoulder guards and clearly
  visible horizontal rows of plates that still read at 57.37 px/m. Do this as part of your next item
  (the Vanguard wears the steel lamellar), then re-render the lineup once. Everything else in the
  lineup is fine for placeholders. Also check the Fire Siphoner's big gloves read as deep brown and
  slightly oversized. (Done in 8b35de5.)
- **Sol, 04:15: the Varangian has moved to hoplite-actions.** Don't start it and don't write in
  `art/varangian/`. After the Sentinel, do the Fire Siphoner aim fix below, then stop.
- **Sol, Fire Siphoner aim (0487a3a), 04:05:** the nozzle points 20-35 degrees up through the whole
  aim, as if firing at the sky. Aiming should bring the nozzle level toward the target at about
  chest height (a little downward is fine), with a braced stance: feet apart, weight forward, both
  hands firm. Do this after the Varangian (your last item), then re-render the aim once.

## The author's directions, quoted (2026-09-26)

### General
- "Before I even make a single sprite, I want some placeholder armor like you've made here for ALL of
  the units."
- "Don't worry about team color yet, I want to have all animations in-place."
- "Don't do sprites yet, we're nowhere near ready."

### Hoplite (hoplite-actions)
- Walk: "the elbow seems to be wiggling, almost like when ragdolls are clipping."
- Grip: "The spear grip is much better. For some reason the pinky finger is extended a bit. That's not
  correct."
- Idle and alert: "The breathing animation isn't necessary, but it might prove useful if you make it a
  bit more subtle. We'll need I think 2 idle animations per unit, and I think we need an alert
  animation ... You just have him stand up, and casually turn his head to glance left, and then right,
  and then looking straight ahead for the majority." The Pikeman carrier has two standing blocks: idle
  (192-221, played after moving and when enemies are near) becomes this alert glance with very subtle
  breathing, and rest (222-253, the old sit slots) becomes the relaxed stance below.
- Rest: "No sitting animation, they don't have to be sitting to be at rest ... Don't throw that away
  though, we may use a sitting animation for a different unit ... Have him standing slightly relaxed in
  the shoulders with the butt of his spear planted firmly while he holds it. Have his shield-arm resting
  his hand on top of his shield, with the bottom of the shield on the ground."
- Cheer: "have him raise his spear and shield at the same time, not one, then the other ... and have him
  bring his arm out a little wider when he raises the spear."
- Melee: "they look very robotic, but it's not bad at all ... make the aimed up and down a little closer
  to the center ... The biggest problem with the attack animations is they seem to cut instantly during
  the thrust, there's no in-between. The overall direction you're going with the attack animations is
  correct, that over and under thrust." Keep all three heights ("if the game uses them, we keep them").
  "On the attacks, his shield arm and shield must come forward a little or maybe he needs to keep his
  face somehow from smashing into the shield."
- Dig and fill moat: "needs the most work ... The shovel doesn't need to spastically wiggle around like
  that. When units in this game take out the shovel to fill the moat, they don't holster, or set down
  their gear. They just appear to have a shovel instead of a weapon. The shield goes over the back, and
  you don't need the spear for the digging animation. You only need the shield on the back for this one.
  The way he's digging is unnatural as well. He's digging reverse grip, like you would with an earth
  auger."
- Deaths: "The falling forward one has the arms outstretched too much. For him to make a more natural
  fall, we might need to simulate some basic ragdoll physics. The arrow death is the best. The arrow will
  have to be fairly thick and large to be seen in-game." Keep all three deaths (the game has three death
  slots).
- Jog (new): "a slight jog animation for the hoplite where he picks his spear up a bit more. He's a
  medium speed unit, not slow, but he'll need the walk animation when in groups with slower units ...
  The spear is fine while walking, but he'll need to carry it, pointed out a little more while
  jogging." The Pikeman has no run slots; author the jog like the walk (16 phases + 16 in-betweens, 8
  facings).
- "Don't worry about the skirt fix." "We still will have to do armor and helmet better at some point,
  but for now, this will do."

### Vanguard (Sol)
- "I am certain I want a javelin unit here, and a heavier melee. He's going to wear shiny steel lamellar
  and steel helmet. wealthier soldier, the typical kite shield of the time. Gripping 3 javelins in his
  shield hand. He'll need a throwing animation and he'll need a thrust and swing animation for the
  sword." Carrier: Skirmisher (`CARRIER_SKIRMISHER.md`).

### Varangian (Sol)
- "The Varangian Guard will need a danish axe, a helmet with the chain skirt. I envision these guys as
  wielding an axe two-handed with a large round shield on their back half the time. the other half
  having a sword and shield ... Oh, and I wanted some that have a one-handed axe and a round shield."
  Medium speed, better melee. Carrier: Swordsman (`CARRIER_SWORDSMAN.md`).

### Sentinel (Sol)
- "Heavy archer will be not unlike the hoplite, so you can use his appearance for now ... He'll need
  melee animations and ranged animations. A stab and a swing not unlike the Vanguard, and he'll have a
  small round shield for melee that's strapped to his back when in ranged combat, a quiver at the hip."
  Melee weapon: hand axe (DESIGN.md) unless the author changes it. Carrier: Archer (`CARRIER_ARCHER.md`).

### Fire Siphoner (Sol)
- "Gold/brass looking lamellar for the fire siphoner and same for his helmet. I want big gloves on this
  guy. You can just use the hand, but make it slightly bigger for now and color it deep brown. Make a
  makeshift fire siphoner and attempt to animate him at rest with it, and aiming it." "A slow,
  semi-heavy unit that does a lot of damage. Needs a clear line of sight." Carrier: Fire Thrower
  (`CARRIER_FIRE_THROWER.md`).

### Cataphract and Border Rider (cavalry)
- Horse: "just try to find a horse for now. CC0 or something with animations for walking, canter, and
  gallop. Even fast troops have different walk speed animations depending." "If you can find a CC0 or
  CCA or some kind of creative commons horse with animations we can use, even if we have to credit the
  creator ... go ahead and get started on that one."
- Border Rider: "a bow and a lance ... we'll need some kind of horse animation." Then: "Border Riders
  will require a spear and a bow." "No armor, we'll just make them look like they are equipped light."
  "When using the bow they will have the spear strapped over the shoulder. Don't give them a shield."
  "We'll need a strap on the border rider lance/spear." "It'll have to have basic physics as they ride."
  Spear in melee, bow at range. Carrier: Horse Archer (`CARRIER_HORSE_ARCHER.md`; horse and rider are
  two layers). The Cataphract runs on the Knight (`CARRIER_KNIGHT.md`); only its horse is wanted
  tonight.

### In-game preview (carrier-measure)
- "I think a better way to review animation might be to preview it in-game even before we have proper
  armor on ... go ahead and get all the animations for all of these units going in-game."

## Progress (updated by the lead)

| Row | Done so far | Next |
|---|---|---|
| hoplite-actions | B3 set in `art/hoplite/actions/`. 1. Pinky curled (84d9d8c; grip file `art/hoplite/actions/grip/power_grip_hand_local_b3.json`, used by every B3 state). 2. Walk elbow smoothed (92d25a8; smooth-loop arm solve in `b3_common.py`, reusable for jog and melee). 3. Melee reworked, 3 heights (8c8ef8e, 799aab3). 4. Dig and fill: shovel only, shield across the back, natural grip (e135024). 5. Alert idle glance (e82b8b7; b3/alert.json replaces b3/idle.json for slots 192-221). 6. Standing rest in slots 222-253 (d19b0e2; b3/rest.json; old sit kept as b3/sit_spare.json). 7. Cheer: spear and shield together (dd74eec). 8. Deaths: gravity topple forward fall, thick 1 m arrow (6882cd1). 9. Jog (5d42711). All nine Hoplite items done at 04:10. A. Jog lighter and more upright (67e3eef; swing-leg heel kick remains, needs a slower donor or hand-keyed legs if the author wants). B1. Varangian Danish axe redone in art/varangian/b3/ (9ad1050): overhead chop + lunging diagonal cut. B2. Sword and shield redone (e36c8cd): overhead cut + lunging thrust. B3. One-handed axe redone (14a0e7b): overhead chop + lunging diagonal cut. C1. Shared ladder climb + fall, Vanguard render (0ef8c4a, art/shared_motions/). C2. Sentinel ladder render (566754d). C3a. Vanguard dig (3880c73). C3b. Sentinel dig (16c6a8f). Done 07:40 | Stopped |
| cavalry | 1. Horse: Quaternius Ultimate Animated Animal Pack (CC0), withers 1.5 m, in art/horse/ (c03a9a6; SOURCES.md). 2. Gaits walk, derived canter, gallop, idle with hooves locked (7d59b2d; Horse_Gaits.blend, horse_gaits.py, carrier mapping in art/horse/README.md). 3. Border Rider mounted walk + gallop, slung spear pendulum physics (df7b382; Border_Rider_Mounted.blend). 4. Standing shot, riding shot, spear melee (2c2eb5d). Bow flip and neck clearance fixed (b727858). Sentinel shot redone level/up/down in art/sentinel/b3/ (369ca61). Ride now uses the shot's bow grip (3b9ed54). Melee re-rendered with the new rein hold (b18963a). Mounted idle + both deaths (40f6de1). Done 06:00 | Stopped |
| carrier-measure | 1. Route found (~02:45): BepInEx 5 plugin hooking the managed `SpriteMapping.SetBodySprite` after the stock code, swapping our sprite per carrier sprite file (Pikeman = file 40, slot = image - 1, in-between frame if present) with our own `Unlit/TeamColour` materials; stock result kept for missing slots; SE 2.10.1; config `BepInEx/config/ByzantinePreview.cfg`; pages at most 4096 px; team colour zeroed. 2. Plugin built (1ea8141, runtime/preview/, 0 warnings, offline checks pass); Hoplite v1 art repacked into 2 pages of 4096 px, all 1,142 Pikeman frames + 128 in-betweens 4. Installed in the game (3f10a22 scripts, fe1836f installed.json): BepInEx\plugins\ByzantinePreview\ + BepInEx\config\ByzantinePreview.cfg; rollback = `pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\rollback.ps1`; game not started. 5. README (c05fa02). 6. B3 Hoplite installed in the game, every Pikeman frame now B3 (d2fbf7a) 7. Vanguard installed over the Skirmisher (a088391; dig, ladder, fall still stock) and the Hoplite arrow death re-rendered | Fire Siphoner, Sentinel, Varangian (Danish axe), Border Rider; the Vanguard's shared dig and ladder alongside |
| Sol | Started 2026-09-26 about 02:31. 1. Outfits for all units + lineup (3881262, log 0f74597); lamellar shape fixed. 2. Vanguard: kite shield, 3 javelins, sword, throw + sword thrust + swing (8b35de5). 3. Fire Siphoner: brass siphon, rest + aim (0487a3a; aim to be levelled, see notes). 4. Sentinel (see log, 385b620). 5. Varangian first pass, 3 loadouts (8fe3ed9). Fire Siphoner aim levelled and braced (17e1342). First list done 04:30. Second list done 05:02: Vanguard walk (40f48b3), run (2bb3433), idle (673d2b1), deaths (9f69b48), both kits | Stopped |
