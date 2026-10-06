# The Lord: animation checklist (Varangian base, 2026-10-06)

The game's Lord asks for these eight animations and nothing else. Source: the native slot survey
in `../ANIMATION_REQUIREMENTS_2026-10-02.md`, from the installed game's Lord handler.
Author 2026-10-06: "Make sure you have a proper list of all needed lord animations".

| # | Animation | When the game plays it | Source for the Lord | State |
|---|---|---|---|---|
| 1 | Calm walk | Peaceful walks: visiting troops and buildings, patrol, returning to the keep | To build: a relaxed walk with the mace carried at rest in one hand | not started |
| 2 | Armed walk | Alert movement. One of its poses doubles as his standing guard at the keep door | Varangian walk R3 with the mace | 3D review |
| 3 | Greeting troops | When he visits and addresses his troops | To build: from the Quaternius talking idle | not started |
| 4 | Inspecting buildings, and his long at-rest stance | Visiting buildings; its first pose is held for long stretches as his rest idle | At-rest stance R1: the Varangian's approved one-handed rest (mace head-down in the right hand) with the relaxed idle's left hand at the hip (`rest_idle.py`). The Varangian's relaxed idle did not work with the mace (author 2026-10-06). The inspection gesture is still to build | rest stance: 3D review; inspection: not started |
| 5 | Attack 1, overhead chop | First swing of the attack cycle (1, 2, 3, 2) | Varangian overhead R9 with the mace, sliding grip | 3D review |
| 6 | Attack 2, sweeping swing | Second and fourth swing | Varangian side swing R21 with the mace | 3D review |
| 7 | Attack 3, diagonal chop | Third swing | To build (no Varangian source) | not started |
| 8 | Death | Every death: melee, arrow, fire | Varangian melee death R4 with the mace | 3D review |

Also filled from these: two spare attack poses the game never shows (a guard pose goes there).
Attacks on buildings reuse attacks 1 to 3.

Not used by the game's Lord (made with the Varangian set, kept only as spares): run, cheer,
separate arrow death, alert idle, relaxed idle.

Every animation must work in all eight facings. Sprites are rendered larger than the Varangian's
to make him bigger in game (author 2026-10-06); no 3D scale-up.

## Model items

| Item | State |
|---|---|
| Mace in the right hand, both hands on the shaft | Grip raised: about a fist of shaft below the lower hand (author: "that grip is a bit too low", "Position the mace better"); 3D review |
| Lord outfit: helmet, cuirass, belt, purple trousers, gold bracers and greaves | 3D review |
| Armoured skirt from the previous Lord (author 2026-10-06: "We'll also need the armored skirt") | Added in place of the Varangian's padded skirt; 3D review |
| Cloak: the Varangian's, unchanged | 3D review |
