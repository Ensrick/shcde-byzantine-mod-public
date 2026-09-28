# Icon Bearer deaths (icon-helper)

The Icon Bearer's three deaths on the Bedouin healer carrier (`art/hoplite/CARRIER_BEDOUIN_HEALER.md`,
"Deaths"), 24 phases x 8 facings each, in the brass outfit of the idle, walk and run
(`../outfit_icon_bearer_brass.blend`, opened read only).

| Death | Carrier | Slots | Timing | Action in `data/deaths.json` |
|---|---|---|---|---|
| Arrow in the chest | state 111 | 896-1087 | 1-23 at 3 updates, 24 held 180 | `Icon_Bearer_Death_Arrow` |
| Struck down | states 114-116 | 1088-1279 | 1-23 at 4 updates, 24 held 60 | `Icon_Bearer_Death` |
| Doubled over | state 113 | 1280-1471 | 1-23 at 4 updates, 24 held 60 | `Icon_Bearer_Death_Doubled` |

- **Arrow:** the arrow (the Hoplite B2 size the author asked for: 14 mm thick, 0.58 m showing) stands out and
  up from his right breast from phase 1. His right hand goes under the wound and stays there, the left goes
  to his belly as it lets go of the icon. His knees buckle and he falls on his back (UAL1 Death01, the Hoplite's
  backward fall).
- **Struck:** the same fall without the arrow; the right hand to his belly, the left to his breast. Both come
  off him once he lies still and drop to the ground beside him.
- **Doubled:** he doubles over with both hands on his belly, sinks to his knees (UAL1 Fixing_Kneeling) and
  topples forward onto his face (the Hoplite B3 gravity topple). His hands go out to the ground as he falls.
- **Standard:** let go as the knees buckle, it drops onto its butt, drifting clear of his feet, and topples
  over it like a rod under gravity (in game time), toward its front. It lands with one small bounce, its back
  up, and lies on its ferrule and the banner's pinned edge.
- **Banner** (`../ib_banner.py`, see `../README.md`, "The banner"): the cloth runs through each death's phases
  at its game time from the idle's phase 1 (`banner_fall`). It is in front of the pole, so it comes down
  first and lies on the ground under the standard, clear of him, his gear, the arrow and the blood.
- **Spathion:** the scabbard hangs from his belt by its mouth and swings about it as he goes down. It ends
  lying flat beside his left leg. It stays on the belt; it does not come loose.
- **Blood:** the Hoplite B2 pool, spreading from phase 19, full in 24.

The arms are keyed goals, not the donor's (Death01 flings them overhead). A hand laid on him lies flat (this
rig's rest hand is cupped) and rides the patch of coat under it rather than a bone, because the body bends
under it. The digits are keyed per frame (`digit_pose_by_frame_wxyz`). The props (standard, sword and
scabbard, arrow) and the blood pool are stored per phase in armature space, and the banner's cloth per phase
in the standard's own space (`banner_nodes_icon_space`).

Run from the repository root (Blender 4.4, headless), then compose the sheet:

```
blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend --python art/icon_bearer/deaths/ib_deaths.py
py -3 art/icon_bearer/deaths/sheet.py deaths
```

`-- quick` builds and checks without rendering; `-- render` renders the saved data again without solving
the body or the props (when only the look changes); `-- data` solves, checks and saves without the review
renders. The banner is run and saved in every mode but `quick`, from the idle's phase 1 in
`../data/idle.json`, so rebuild the idle first when the banner changes. The review sheet and movie still show
the painted panel. Review: `review/deaths_sheet.png` (key phases from the game
camera at facings 1 and 3 plus a three-quarter view) and `review/ib_deaths_game_timing_40fps.mp4` (the
three deaths back to back at game timing).
