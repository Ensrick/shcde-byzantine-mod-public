# Night shift, 2026-09-26

**Status: ACTIVE.** If this line ever says **HOLD**, finish only the file write you are in the middle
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
| hoplite-actions (Claude) | `art/hoplite/actions/` | Hoplite revisions |
| cavalry (Claude) | `art/horse/`, `art/border_rider/` | Horse for the Cataphract and Border Rider, then the Border Rider |
| carrier-measure (Claude) | `art/preview/`, `runtime/preview/` | In-game preview of the animations |
| Sol (Codex) | `art/outfits/`, `art/vanguard/`, `art/sentinel/`, `art/fire_siphoner/`, `art/varangian/` | 1. Placeholder wearables (armour, helmets, gloves, clothes) for every unit and one lineup render. 2. Vanguard, 3. Fire Siphoner, 4. Sentinel, 5. Varangian: props and the animations listed below, one at a time |

Only the lead (Claude) edits `DESIGN.md`, `art/ANIMATION_TRACKER.md` and this file. Sol logs its
progress in `art/night_shift_log_sol.md`. If Claude's usage runs low, the lead hands the Claude rows
to Sol with their progress noted in the "Progress" section at the end of this file.

## Rules

- **Blender 4.4, headless only:** `--background -t 2 --factory-startup`, started with Start-Process and
  `$p.PriorityClass = 'BelowNormal'`, `BLENDER_USER_RESOURCES` pointed at your own scratch folder. One
  Blender process at a time per agent. No GUI, no desktop control.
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
| hoplite-actions | Nothing yet tonight (B2 states from 2026-09-25 are the starting point) | 1. pinky + walk elbow |
| cavalry | Nothing yet | 1. find the horse |
| carrier-measure | Nothing yet | 1. find the route for preview sprites |
| Sol | Started 2026-09-26 about 02:45 | 1. outfits |
