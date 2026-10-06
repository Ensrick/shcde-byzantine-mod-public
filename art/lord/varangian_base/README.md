# The Lord on the Varangian model (Claude, 2026-10-06)

State: **PROPOSED**, author review pending. No sprites, export or install.

Author decision 2026-10-06 (DESIGN.md, "Lord built on the Varangian model"): use the Varangian
model and its approved two-handed Danish greataxe animations, with the Lord's mace in place of the
axe. The model is not scaled up; the Lord's larger size will come from rendering his sprites
larger. The mace must fit his hands.

## Round 1: the mace in all nine approved greataxe animations

`mace_on_varangian.py` reads each approved Varangian scene (never writes it) and saves a Lord copy:

- The approved mace (R20, from the Lord asset library) is parented to the Varangian's axe object.
  The axe is hidden but still animated, so the mace follows every approved axe motion and stays in
  the right hand, which carries the axe socket.
- **Size:** the mace keeps its proportion to the figure. The rebuilt Lord was 1.112 times the
  base, so the mace is scaled by 1/1.112, giving a 1.10 m mace (the axe is 1.38 m).
- **Grip:** the mace lies on the axe's haft line.
  - Two-handed actions: the butt sits 6 cm below the lower palm, so both hands hold the lower
    shaft (author on the rebuild: "too high up the shaft in both hands").
  - One-handed (the relaxed idle, where he leans on the axe): the palm sits 12 cm below the head.
    This keeps the author's earlier rest-pose wish: "bring the head of the mace up a bit ...
    keeping his hand from clipping into the head".
  - The overhead chop slides the hands almost the whole length of the axe haft. The mace slides
    smoothly through the grip, so both palms stay 6 cm above the butt and 7 cm below the head.

| Action | Source (art/varangian/review/) | Scene (D:/CodexArtBackups/lord-varangian/) |
|---|---|---|
| Alert idle | danish_alert_idle_r1 | Lord_Alert_Idle.blend |
| Relaxed idle | danish_relaxed_axe_angle_r3 | Lord_Relaxed_Idle.blend |
| Walk | danish_walk_upright_r3 | Lord_Walk.blend |
| Run | danish_sprint_carry_r8 | Lord_Sprint.blend |
| Overhead chop | danish_overhead_extension_r9 | Lord_Overhead.blend |
| Side swing | danish_horizontal_arm_drive_r21 | Lord_Horizontal.blend |
| Cheer | danish_cheer_r1 | Lord_Cheer.blend |
| Melee death | danish_forward_death_r4 | Lord_Melee_Death.blend |
| Arrow death (Varangian's is still PROPOSED) | danish_arrow_death_r1 | Lord_Arrow_Death.blend |

Each scene has a `.json` report beside it with the margins actually reached.

Review: `reel.py` plays the actions one after another (front view, every third frame, one palette
and no dithering). Output: `lord_mace_reel_r1.gif` plus a grip close-up, also in the author's
Downloads (`lord_varangian`). The same palette fix went into `../rebuild/package_review.py`; per-frame GIF
palettes had made the gold shimmer ("the model and armor are flickering again").

## Next

Dress him as the Lord: his helmet, cuirass, belt and boots. Remove the Varangian's back shield.
Build his cloak the way the other units' cloaks are built.
