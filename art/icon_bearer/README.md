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
- **Icon standard** (our own art, `ib_common.build_icon`): a 1.62 m wooden pole with an iron ferrule, a
  gold crossbar, a gold-framed panel 0.34 x 0.44 m painted on both faces (deep blue field, a gold halo
  round a face, a red robe) and a gold cross finial. It is held upright in the left hand, 0.30 m above
  the butt, in the Hoplite B3 power grip mirrored.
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
`.bak.v<n>`, which git ignores.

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
