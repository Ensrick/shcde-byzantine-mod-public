# Icon Bearer animation checklist

Carrier: Bedouin healer ([slot table](../hoplite/CARRIER_BEDOUIN_HEALER.md)). Current outfit: helmet 10, gold lamellar,
team sleeves, the R85W cape and the R84D banners. [Machine-readable](ANIMATION_CHECKLIST.json); per-action history in
[APPROVALS.md](APPROVALS.md). Updated 2026-10-06.

**Every animation is author-approved in 3D. Sprites (R96, team colours approved) INSTALLED 2026-10-07 for the author's in-game check; the two attacks wait for a runtime route (I-05).**

| Animation | Carrier slots | Status | Version / evidence | Author |
|---|---|---|---|---|
| Idle (relaxed state 1, alert state 2 = phases 1-9) | 640-895 | Author-approved in 3D | R89 [idle_r89](review/idle_r89/README.md) | "Good, let's get the death's done" |
| Walk: raised standard, drawn sword | 0-127 + x | Author-approved in 3D | R86 [walk_r86](review/walk_r86/README.md) | "Excellent, next!" |
| Run: sprint, forward lean, standard tipped forward | 1472-1599 + x | Author-approved in 3D | R88 [run_r87](review/run_r87/README.md) | "Excellent! Next?" |
| Attack 1: stepping thrust | none on the healer (runtime route) | Author-approved in 3D | R94 [thrust_r92](review/thrust_r92/README.md) (R61 motion, R61 grip, wrist tilted so the blade lines up with the arm) | R61: "That's good, now a horizontal swing."; R94: "Excellent! Much better." |
| Attack 2: horizontal cut | private cut512-1023 | INSTALLED0.1.6; author confirms cloak rest fixed | R17/R19 at80%,64 phases/eightfacings; [delivery](review/varangian_cut_install_r20/INSTALL_CURRENT.json) | Exact thrust/Cheer preserved;61-beat clock/continuous chaining offline gates pass; author live verdict pending |
| Arrow death | 896-1087 (111) | Author-approved in 3D | R90 [deaths_r90](review/deaths_r90/README.md) | "The ranged death is fine" |
| Melee death | 1088-1279 (114-116) | Author-approved in 3D | R91 [deaths_r90](review/deaths_r90/README.md) | "Excellent!" |
| Disease death (doubled-over slot 113) | 1280-1471 (113) | Same approved R91 motion, rendered without the blood (DESIGN.md "Death and ladder requirements") | R91 | rule: "exact same animation as melee death but without the blood splatter" |
| Heal / blessing | 384-639 (state 7) | Not needed | | "He has an aura he's not healing like the healer" |
| Third attack | | Not needed | | "Two attacks will be enough" |
| Fire death | | Shared by all units | | |

Not on the healer carrier: celebrate, sit/rest, dig/fill moat, ladder climb, fall from height.

Open beyond the art (ISSUES.md I-03 to I-06): the healer has no melee states, so the two attacks need a runtime route;
the runtime must keep him out of the heal state (or map its slots to the idle); the run's 4.1 m stride vs game travel
(as the Hoplite); one frozen sprite export of every approved action. No sprites, atlas or installs have been made from
these 3D approvals yet.

## Victory review, 2026-10-07

Two sword raises and gentle standard waves are PROPOSED in 3D (R5); [review](review/victory_r1/README.md), [current](review/victory_r1/CURRENT.json). This is not author approval or installed Cheer. The earlier source-approval/export statements above are historical; current installation is recorded in runtime/units/installed.json and runtime/icon-bearer/installed.json. Existing approvals remain unchanged.

## Vigorous synchronized victory review, 2026-10-07

R5 received further direction: more vigor and both hands together. The complete R7 correction is PROPOSED in 3D; [review](review/victory_r6/README.md), [current](review/victory_r6/CURRENT.json). Exact saved sword/standard peaks now coincide, stronger torso and standard movement has fresh cloth. Historical R5 scene/media remain protected. No export/install/author acceptance yet; existing other-action approvals unchanged.

## Natural banner victory review, 2026-10-08

R7 banner physics received author changes requested; the first free-cloth R8 trial also failed self-review. The complete R11 correction is PROPOSED in 3D; [review](review/victory_r8/README.md), [current](review/victory_r8/CURRENT.json). Exact sword/standard peaks coincide; more effortful torso/standard movement has fresh cloth with original constraints/forces and a single conforming print. R7/R8 scenes and failure evidence remain protected. No export/install/author acceptance yet; existing other-action approvals unchanged.

## Approved cheer delivery, 2026-10-08

Author approved exact R11 on2026-10-08: "Fine good enough, get it installed". INSTALLED 0.1.5: 136 phases at30fps x eight facings, source team masks R96 .374/full strength and native cloth throughf220. Private companion playback reads the existing developer Cheer clock and exact living Icon Bearer identity; no Healer state7 or new native hook. Actual0.1.4 Paint RED/candidate GREEN,2190 production managed loader/paint checks in desktop and installed game Mono, protected compiled native/combat/pace/size38 methods unchanged; complete atlas and dependency gates. Native-menu BroadCheer enabled at installation. Existing attacks, movement, deaths, aura, voices and other units preserved. Author in-game verdict remains pending. See runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md and art/icon_bearer/review/victory_r8/CURRENT.json. Post-install whole-install ABI/native-site audit PASS; see CHEER_INSTALL_VERIFICATION_2026-10-08.json. Live feature acceptance remains pending.
