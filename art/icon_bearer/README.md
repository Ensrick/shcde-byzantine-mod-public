# Icon Bearer (hoplite-actions)

A quality placeholder for the Icon Bearer on the Bedouin healer carrier
(`art/hoplite/CARRIER_BEDOUIN_HEALER.md`), built one state at a time (art/NIGHT_SHIFT.md, evening task).

- **Outfit:** `outfit_icon_bearer_brass.blend` here, built by `ib_outfit.py` (the author, 2026-09-26:
  gold armour like the Fire Siphoner's): Sol's Fire Siphoner armour from `art/outfits/outfit_common.py`,
  imported read only, the brass lamellar coat and the brass helmet, his own hands (not the Fire
  Siphoner's big gloves). Where the recipe's coat met the body it is fixed in our copy: its upper corners
  lay inside the shoulders (the tunic showed through) and are kept outside the torso, its hem now
  follows the thighs as the tunic's skirt does (the skirt's flaps swung out in front of it in the run),
  the belt buckle came through the coat and is hidden, and the mail slit liner's top came through the
  lowest rows and is cut. The builders open it read only and never save it. It replaced Sol's cloth and cap
  (`art/outfits/outfit_icon_bearer.blend`).
- **Metal look** (the author, 2026-09-27: every helmet looks metallic, brass keeping its colour):
  `ib_common.metal_look`, called by `setup()`, makes the brass helmet polished metal (metallic 0.9,
  roughness 0.3) and the coat's plates and shoulder guards softer metal (0.6, 0.45: at the helmet's values
  they blew out into white blocks at the game scale) at render time. The reviews render as the in-game
  sprites do (`ib_common.setup_render`: Cycles with the sprite rig of `art/hoplite/sprites/`, in place of the
  Hoplite kit's Workbench, which shows no metal as metal). Before and after: `review/helmet_look.png`
  (`ib_helmet_look.py`, then `py -3 art/icon_bearer/ib_sheet.py helmet look`).
- **Standard** (our own art, `ib_common.build_icon`; the author, 2026-09-27: "for the Icon Bearer, the
  standard he's carrying should it not be the cross with the disks?"): a 1.62 m wooden pole with an iron
  ferrule, a gold crossbar near the top and a gold cross finial, and hung from the crossbar a cloth banner,
  a bandon 0.40 x 0.40 m with three 0.12 m streamers: the field in the team colour, the cross with four
  golden discs in gold (`art/shared_gear/shield_icons`, four_discs_cross). The cloth hangs in front of the
  pole and faces forward, the way he faces (the author, 2026-09-27: "The icon Bearer holds the banner
  backwards"), so from the front the pole is behind it. It replaced the painted icon panel; see "The
  banner" below. It is held upright in the left hand, 0.30 m above the butt, in the Hoplite B3 power grip
  mirrored.
- **Spathion** (`var_common.build_sword_procedural`, from `art/varangian/b3/`, asked for by its procedural
  name so that no downloaded model can take its place) sheathed in a leather scabbard at his left hip, hilt
  low and forward, clear of the left elbow. The carrier has no melee, so it stays sheathed.
- **Hands:** left in the power grip; right relaxed (each digit 30 % of the way from rest to the grip).
- **Tools:** the Hoplite B3 and Varangian B3 kits, imported read only (no bytecode written beside them,
  outputs pointed here).

| State | Carrier slots | Builder | Data | Review |
|---|---|---|---|---|
| Walk | 0-127 + x (16 phases + 16 x) | `ib_walk.py` | `data/walk.json` | `review/walk_sheet.png`, `review/ib_walk_game_timing_40fps.mp4` |
| Run | 1472-1599 + x (16 phases + 16 x) | `ib_run.py` | `data/run.json` | `review/run_sheet.png`, `review/ib_run_game_timing_40fps.mp4` |
| Idle | 640-895 (32 phases) | `ib_idle.py` | `data/idle.json` | `review/idle_sheet.png`, `review/ib_idle_game_timing_40fps.mp4` |
| Blessing (heal, state 7) | 384-639 (32 phases) | `ib_bless.py` | `data/bless.json` | `review/bless_sheet.png`, `review/ib_bless_game_timing_40fps.mp4` |
| Deaths (states 111, 113, 114-116) | 896-1471 (3 x 24 phases) | `deaths/ib_deaths.py` | `deaths/data/deaths.json` | `deaths/review/deaths_sheet.png`, `deaths/review/ib_deaths_game_timing_40fps.mp4` (see `deaths/README.md`) |

Run from the repository root (Blender 4.4, headless), then compose the sheet:

```
blender --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend --python art/icon_bearer/ib_outfit.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend --python art/icon_bearer/ib_walk.py
py -3 art/icon_bearer/ib_sheet.py walk
```

The first line rebuilds the outfit (only when `ib_outfit.py` changes); the older file is renamed
`.bak.v<n>`, which git ignores. Every builder takes `-- quick` (solved and checked, nothing written) and
`-- data` (solved, checked and saved, without the review renders).

The review sheets and movies still show the painted panel: the data were remade with the banner in
`data` mode (the author judges it in the game).

## Walk

UAL1 Walk_Loop sampled 32 times on the approved upright posture, feet locked to a moving ground (the
Hoplite B3 walk's method). The right arm keeps 70 % of the donor's swing. The left fist rides the chest
at his left side, forward of the hip, with 12 % of the donor's hand swing; the pole stays vertical. The
fist's turn on the pole and the elbow swivel are fitted by a smooth loop, and every sample is solved
again at them. The fist sits where the upper arm hangs and the forearm is level, so the wrist stays
straight. The movie shows each phase and each x frame for 1 update (32 a cycle, the carrier's walk).

## Run

The same build (`ib_walk.build`) on UAL1 Jog_Fwd_Loop as a steady run: 55 % of the clip's leg motion,
the hips 6 cm higher than its crouch, the torso leaning 8 deg, the pole tipped 8 deg forward and the fist
3 cm higher. The stride is 2.2 m a cycle, about twice the walk's, as the carrier moves him four tiles a
run cycle against two a walk cycle. The movie shows each phase for 2 updates and each x frame for 1
(48 a cycle).

## Idle

UAL1 Idle_Loop sampled 32 times round its loop on the upright posture, feet on the canonical stance, the
right arm hanging relaxed, the icon held as in the walk. From phase 9 his eyes go up to the icon (head,
neck and a little of the chest), hold through 14-21 and come back by 25. Phases 1-9 are breathing only,
which suits state 2's short 1-9 ping-pong; state 1 loops 1-32 with holds at 1, 9 and 26.

## Blessing (his special, the carrier's heal)

The idle's breathing body underneath, so phase 1 is the idle's phase 1 and 32 flows back into it. In
1-8 he straightens, the chest lifts and leans back 5 deg, and his eyes go up to the icon. The icon rises
from the walk's hold to above his shoulder: the fist goes up to 1.50 m, the highest place where the
wrist stays straight, and the pole follows 80 % of his lean and sway. The right hand comes up by his
head, palm out. In 9-24 the right hand traces a cross in the air (up, down, across and back) while he
sways from side to side with the icon; in 25-32 he settles back. The left arm is solved over the whole
loop at once with the Hoplite B3 dig's arm path (`ib_common.path_left`), since its hold changes too much
for a single smooth fit. The right arm is solved at the cross's key phases, eased between them and
blended with the idle's hanging arm.

## The banner

Built at render time from the standard: no asset file. `ib_common` builds and shapes it, `ib_banner.py`
moves the cloth.

- **Build:** a lattice of nodes 4 cm apart (11 x 11 over the field and the three streamers, 142 in all), its
  top row pinned under the crossbar's front edge, 4.2 cm in front of the pole's axis (-Y in the standard's
  own space, his forward): the cloth hangs in front of the pole and faces forward, and the crossbar reaches
  forward to it. The render mesh is finer (1533 vertices, no edge much over 1.2 cm, so it cannot cut the
  pole where the cloth presses on it) and carries the emblem's outline; each of its vertices is a fixed
  blend of the lattice nodes round it (`ib_common.banner_mesh`, `pose_banner`, which also keeps it off the
  pole).
- **Cloth:** position-based, 480 steps a second. Gravity and air drag; in the walk and the run 35 % of his
  pace as a steady push (a stiffened banner does not stream out flat), which presses it back on the pole.
  Stretch, shear and bending constraints; in the loops a weak spring toward its flat hang. Colliders: the
  pole, his body and gear as posed at the nearest sample, the ground with friction; the crossbar as a stop
  (the cloth never rises above its top edge); and a wall at the pole across the cloth's whole width, so the
  cloth never goes behind the pole: pressed back, it lies flat on the pole instead of wrapping round it,
  and the cross and discs stay whole from the front.
- **Timing:** a loop (walk, run, idle, blessing) runs at the carrier's game time until it repeats and the
  last cycle is kept, joined within 0.4 mm; a death runs through its phases at its game time from the
  idle's phase 1, with no shape spring, so the banner falls with him. The standard falls toward its front
  and lands with its back up, so the cloth comes down first and lies on the ground under it; the lying
  standard rests on its ferrule and the cloth's pinned edge (`deaths/ib_deaths.py`, `icon_drop`).
- **Data:** each action in `data/*.json` and `deaths/data/deaths.json` carries `banner_nodes_icon_space`, per
  frame the lattice's nodes (x, y, z in the standard's own space, one flat list); `meta.banner` is
  `ib_common.BANNER`.
- **Checks:** per sample or phase, the banner's triangle pairs with every body mesh, his gear and the rigid
  standard, and its lowest point. It meets nothing in the walk (0 of 32 samples), the run (0 of 32), the
  idle (0 of 32 phases), the blessing (0 of 32) or the deaths (0 of 72 phases), and stays at least 4 mm
  above the ground.
- **Team colour:** the field's material, `IB_Banner_Team`, carries `team_colour` over a neutral albedo of
  0.67, so the atlas's mask pass marks it red; the gold emblem (`IB_Banner_Gold`) is not team colour. The
  reviews show the field in palette 1 (red) as the game tints it (`ib_common.setup_render`, `REVIEW_TEAM`);
  the atlas renders it neutral. `banner/team_colour_test.ps1` renders 13 frames across the states with the
  banner posed, packs them into a test atlas (`--preserve-team-colour --team-mask-strength 0.76`), runs
  TeamMaskChecks on it (`banner/teammask/`) and writes `review/ib_banner_team_colour.png` (palettes 1 and
  2 by the game's shader equation, neutral and the mask). At fab89bd: PASS, team mask red in 3441 pixels
  over the 13 frames, the manifest agreeing.
- **The atlas** (carrier-measure's `runtime/preview/tools/unit_icon_bearer.py`): `ib.build_icon` builds the
  banner at rest; each frame needs `ib.pose_banner(icon, ib.banner_row(action, i))` once the standard's
  matrix is set, and `IB_Banner` belongs in `SHADOW_EXCLUDE` with the pole (its shadow alone would lie on
  the ground apart from his). `banner/unit_icon_bearer_banner.py` does both for the test.
