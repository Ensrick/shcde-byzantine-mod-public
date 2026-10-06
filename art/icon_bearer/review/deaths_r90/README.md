# Icon Bearer R90 deaths: melee and arrow on the current outfit

Author, 2026-10-06: "Good, let's get the death's done", on the scope: two unit-specific deaths, melee and arrow,
as the Sentinel; the melee death also fills the healer carrier's doubled-over slot (state 113); fire is shared.
Status: **3D review candidates, author review pending.** No sprites or game files.

## Sources

| | Arrow (state 111) | Melee (states 114-116 and 113) |
|---|---|---|
| Motion | Hoplite R2 back/arrow death, `art/hoplite/actions/death_physics_r2/death_back_arrow_phases.json` (author "it works for the ranged death") | Hoplite R4 knees-first forward death, `art/hoplite/actions/death_physics_r4/death_forward_phases.json` (author "That will do, let's use that, we'll need blood pooling for both") |
| Same route as | Sentinel R57 arrow death, approved 2026-10-06 | Sentinel R57 melee death, approved 2026-10-06 |
| Carrier timing | 24 phases at 3 updates (75 ms), phase 24 held | 24 phases at about 4 updates (100 ms) |

Both sources were built on `Byzantine_Spearman_UniformScale_CANDIDATE.blend`, the Icon Bearer's base; the rest
matches exactly (largest difference 0.0), so the 25 body bones apply 1:1. Phases keep their physical source timing
(30 fps, 82 frames) in the 3D scene; `phases_review.gif` plays them at carrier timing.

## What happens

- **Arms and hands:** until he lets go, each arm is the approved R48 alert idle arm (standard planted in the left
  hand, sword low in the right); the idle arm holds through the release phase, then hands back to the source arm over
  two phases (Sentinel R57), and the hand relaxes from the fist.
- **Standard:** let go at phase 1 as he is struck, leaning 6 deg away from him; it topples under gravity in a Blender
  rigid-body (Bullet) simulation against the floor, butt planted (arrow: forward-left while he falls back; melee: out
  to his left while he falls forward). The landed standard rests on its crossbar edge: its pose is lifted at most
  34 mm so the banners' sewn edges stay above the floor.
- **Sword:** let go before he hits the ground (author's Sentinel rule): arrow at phase 2, melee at phase 7. The blade
  swings 25 deg outward about the grip as he lets go, then falls under gravity; it lands at his right side.
- **Arrow death:** an arrow in the chest from phase 1, built from the source's arrow settings (0.58 m showing).
- **Blood pool:** phase 24, the source's pool (`make_blood` settings, seed 7).
- **Cloth:** the accepted R85W cape and R84D banner recipes, plus a solid floor collider for both, and the accepted
  R85W recovery drag (air 1 to 12) from phase 18; the banners' headwind fades out over the same phases.

## Rejected attempts (kept as `.bak` files in each D: folder)

1. With the arms as corpse colliders, Bullet blasted the items out of the gripping hands.
2. The banners' headwind field also pushed the rigid bodies, so the sword flew 2-3 m. Gravity is now the only force on them.
3. Ground-only drops let his legs sweep through the sword. The corpse colliders are back now: body, legs, feet and lamellar, not the arms.
4. The render floor plane is thin and too small, and the cloth went through it; it is now a 20 m floor box.
5. With pole and ornaments as its only collision shape, the standard landed with the banner's sewn edge under the floor; it is now lifted. Adding the banners to the collision shape instead made it sink.

## Results


### Arrow

Candidate `D:/CodexArtReviews/icon_bearer_death_arrow_r90d/icon_bearer_death_arrow_r90d_LOCAL.blend`, SHA-256 `b8074156bf1543d4a0c20e8b70cc2b49e257cdb5a49dc079e00fde9e016a1570` (after the blood-timing fix; keep its `blendcache_` folder). Media: `phases_review.gif` (24 phases at carrier timing), `death_review.gif` (real time, every second frame, four views), `death_sheet_*.png`, `phases_sheet_*.png`.

| Check | Result |
|---|---|
| Rest vs source base | identical (0.0) |
| Items vs corpse after release (13 sampled frames) | 0 contacts; only the grip while held |
| Sewn cape/banner edges | under .001 mm from targets |
| Cloth vs floor | above the floor box (a few pendant-weight points dip briefly) |
| Cape vs body and gear (87 sampled frames, rendered thickness) | max pairs {"Male_Peasant_Body": 18, "IB_Varangian_Lamellar_Torso": 473, "Byzantine_Padded_Sleeve_R": 120, "IB_Scabbard": 106} |
| Cape self-contact (raw) | max 2354 pairs |
| Banner vs helmet | 0 |
| End of the 3 s hold | cape and banner shimmer 75.4 / 108.4 mm/s RMS (collision corrections around a fixed drape; ribbons under 5 mm/s) |

### Melee

Candidate `D:/CodexArtReviews/icon_bearer_death_melee_r90d/icon_bearer_death_melee_r90d_LOCAL.blend`, SHA-256 `ab539e901f50e79ee548eca745120630de676872714f2fce185dcf5f7164cbb6` (after the blood-timing fix; keep its `blendcache_` folder). Media: `phases_review.gif` (24 phases at carrier timing), `death_review.gif` (real time, every second frame, four views), `death_sheet_*.png`, `phases_sheet_*.png`.

| Check | Result |
|---|---|
| Rest vs source base | identical (0.0) |
| Items vs corpse after release (13 sampled frames) | 0 contacts; only the grip while held and the sleeve as the sword leaves the hand (phase 7) |
| Sewn cape/banner edges | under .001 mm from targets |
| Cloth vs floor | above the floor box (a few pendant-weight points dip briefly) |
| Cape vs body and gear (87 sampled frames, rendered thickness) | max pairs {"Male_Peasant_Body": 633, "IB_Varangian_Lamellar_Torso": 36, "Male_Peasant_Arms": 191, "Byzantine_Padded_Sleeve_R": 352, "Male_Peasant_Legs": 541, "Male_Peasant_Feet": 50, "IB_Spathion": 355, "IB_Scabbard": 110} |
| Cape self-contact (raw) | max 2192 pairs |
| Banner vs helmet | 0 |
| End of the 3 s hold | cape and banner shimmer 100.2 / 165.6 mm/s RMS (collision corrections around a fixed drape; ribbons under 5 mm/s) |

Known defects (shown, not hidden): arrow, the cape is pressed under his back and the lamellar back plates cut into it while he lies on it (hidden under him from the game camera); melee, the cape balloons over his back in phases 13-18 and, once he is prone, passes into his body, legs, right sleeve and the dropped sword in places; both, the cape bunches (self-contact in the thousands of pairs) and the lying banners shimmer by a few mm a frame. The standard's pole rests up to 34 mm off the floor on its crossbar edge. Visual review (agent): every rendered frame of both deaths opened (4 x 87 real-time, 2 x 24 phases). Author review pending.

## R91 melee: head fix (author 2026-10-06)

Author: "A lot of them have this issue where the head seems to bend down and hit the ground first. Other than that, this is great"; "The ranged death is fine" (arrow R90 accepted as is). In the R4 source's forward topple the neck folds 45-50 deg (phases 15-18) and the head reached the ground ahead of the chest (phase 17: head 0.10 m, chest 0.25 m). R91 caps the head's bend from the chest line at 15 deg in phases 13-18, 20 deg at 19 and 24 deg at 20, then the source's 27 deg resting angle; spread over neck_01 and Head (`build_death_r90.py` HEAD_CAP). Now the chest lands first (phase 19: chest 66 mm, head 82 mm off the ground). Fixes applied: [{"phase": 15, "bend_before_deg": 45.4, "bend_after_deg": 15.0}, {"phase": 16, "bend_before_deg": 49.8, "bend_after_deg": 15.0}, {"phase": 17, "bend_before_deg": 46.8, "bend_after_deg": 15.0}, {"phase": 18, "bend_before_deg": 48.7, "bend_after_deg": 15.0}, {"phase": 19, "bend_before_deg": 29.1, "bend_after_deg": 20.0}, {"phase": 20, "bend_before_deg": 26.5, "bend_after_deg": 24.0}]. The blood timing fix is now in the builder (visible at phase 24).

Candidate `D:/CodexArtReviews/icon_bearer_death_melee_r91/icon_bearer_death_melee_r91_LOCAL.blend`, SHA-256 `fdb638530a45993d3bc121a112456798d503139ff66f4a7c7f5832235e68df30`. Media: `phases_review.gif`, `head_before_after.png`, `death_review.gif`. Items vs corpse after release: 0. Cape vs body/gear max pairs {"Male_Peasant_Body": 799, "IB_Varangian_Lamellar_Torso": 32, "Male_Peasant_Arms": 192, "Byzantine_Padded_Sleeve_R": 384, "Male_Peasant_Legs": 631, "IB_Spathion": 345, "IB_Scabbard": 110, "IB_Helmet10_shell": 16}; cape self-contact max 4298 (R90: 2192). Same cloth recipe as R90. Author review pending.
