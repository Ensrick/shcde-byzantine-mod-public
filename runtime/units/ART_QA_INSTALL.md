# One-unit art QA deploy

Use `install_unit_art.ps1` only after a new **complete** atlas is packed. It changes one
`ByzantineUnits/units/.../body_*` folder in the game. The DLL, other units, editor button art,
audio, other plugins and config remain byte-identical. The game must be closed for a real
install. The script never launches it. `-DryRun` is read-only and checks the installed receipt,
candidate manifest, PNGs, slot table, complete coverage report, and `sources.json` input and
prepared-gear hashes. The old atlas and receipt are kept in `runtime/units/backups/`; use
`rollback_unit_art.ps1` to restore the immediately preceding art-only update.

Before any deploy, verify that the source atlas is a fresh build. The **currently installed**
Vanguard and Varangian atlases under `runtime/preview/out/identity_units` match the existing
game files. Their source files have since changed, so their old `sources.json` hashes fail the
new deploy preflight. A source commit or a review PNG alone is not an installed change.

The units are the Vanguard, the Varangian (with `-Loadout`), the Sentinel and the Icon Bearer.
- **Sentinel:** a candidate is either a jog-only repack of the installed atlas (its manifest's
  `framesFrom` names `atlas`) or a full identity build. A full build is checked like the other
  units: its complete coverage report, and every input and prepared-gear hash in its `sources.json`.
- **Icon Bearer:** it shows no third-party gear, so its `sources.json` may list none.
- These art-only swaps leave the editor buttons and the Byzantine tab pictures as they were. The
  next full install brings those.

## Vanguard look 2

The author approved look 2. Its new pointed steel helmet, shorter lamellar, subdued team-color
cloth, shield, sword, javelins, scabbard and three relaxed-idle clips are being rendered at
`runtime/preview/out/vanguard/raw`. Wait until **every** block from `unit_vanguard.BLOCKS`,
plus `dig`, `ladder_climb`, and `ladder_fall`, has a complete `frames.json` from the same
current source. The atlas must be built with `-TeamColour -MaxSlot 3195`; the three private
idle clips occupy slots 2428–3195 and require the already installed Units 0.1.23 route.
Inspect native-size facings, the mask, all kit transitions, and the complete coverage report.
Do not pack a mixed old/new atlas while the headless Blender jobs are still producing blocks.

```powershell
pwsh -File runtime/preview/tools/build_identity.ps1 -Unit vanguard -AlsoUnits vanguard_motions -TeamColour -MaxSlot 3195 -Blocks walk_javelin,walk_sword,run_javelin,run_sword,melee,idle_javelin,idle_sword,throw,death_arrow,death_back,death_forward,idle_clip_spin,idle_clip_glance,idle_clip_swing,dig,ladder_climb,ladder_fall
pwsh -File runtime/units/install_unit_art.ps1 -Unit Vanguard -AtlasPath runtime/preview/out/identity_units/Vanguard/body_skirmisher -DryRun
```

If the full render, native-size review and dry run pass, install that one atlas with the same
command without `-DryRun` when the game is closed. Record the exact install time, receipt hash
and in-game QA result in `CURRENT_STATUS.md`; do not call it visible before the next game load.

## Sentinel grounded jog, separate QA install

`runtime/preview/out/sentinel_grounded_candidate/packed/Sentinel/body_archer` is a surgical
candidate that changes only the 256 jog slots. The installer independently compares every
crop, mask, pivot and PPU against the *currently installed* Sentinel, requiring all 1,623
non-jog slots to match and at least 200 jog slots to differ. It also verifies the grounded
source Blend and base index hashes. Its validated render changed all 256 jog slots. This
candidate still uses the old Sentinel equipment; if a newer look-2 equipment atlas is packed
first, rebuild the jog from that look so the equipment does not pop on the run transition.

```powershell
pwsh -File runtime/units/install_unit_art.ps1 -Unit Sentinel -AtlasPath runtime/preview/out/sentinel_grounded_candidate/packed/Sentinel/body_archer -DryRun
```

The first Sentinel-only pass installed at 20:26 on 2026-09-27. A cadence-matched revision
installed separately at 20:56 after a clean dry run: two grounded strides per native run
cycle. The installer verified all 128 plugin files, preserved 124 files outside the
Sentinel atlas, and created backup `runtime/units/backups/20260927-205638-unit-art`.
The 20:56 jog has not been loaded or accepted in game yet. Keep future Vanguard and
Sentinel equipment swaps separate.

## Varangian newer armor and helmet

All three loadouts currently installed still use the prior art. The Nordwar lamellar and
mayconcorreia67 helmet are review renders only. `art/varangian/gear/NOTES.md` reports arm and
helmet intersections in attack, celebrate and death frames (some over 100 intersecting points),
a back-shield collision in Danish death C, and Danish axe grip in-betweens to finish. Resolve
and review those before a full three-loadout render and pack. Each loadout has its own atlas
and should be installed and QA'd separately:

```powershell
pwsh -File runtime/units/install_unit_art.ps1 -Unit Varangian -Loadout danish_axe -AtlasPath runtime/preview/out/identity_units/Varangian/danish_axe/body_swordsman -DryRun
pwsh -File runtime/units/install_unit_art.ps1 -Unit Varangian -Loadout sword_shield -AtlasPath runtime/preview/out/identity_units/Varangian/sword_shield/body_swordsman -DryRun
pwsh -File runtime/units/install_unit_art.ps1 -Unit Varangian -Loadout one_hand_axe -AtlasPath runtime/preview/out/identity_units/Varangian/one_hand_axe/body_swordsman -DryRun
```

The dry run refuses a stale `sources.json`, incomplete atlas, invalid page/hash/slot table,
missing coverage report, or installed-file drift. The current old atlases correctly fail the
stale-source check. The synthetic end-to-end test, which uses a private fake game folder, is:

```powershell
pwsh -File runtime/units/checks/test_unit_art_installer.ps1
```

To undo the last one-unit art swap after in-game review, close the game and run:

```powershell
pwsh -File runtime/units/rollback_unit_art.ps1 -DryRun
pwsh -File runtime/units/rollback_unit_art.ps1
```
