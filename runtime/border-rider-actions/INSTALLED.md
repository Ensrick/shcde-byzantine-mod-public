# Border Rider R138 installed test version
**2026-12-08 readback:** addon remains absent. [R170](../../art/border_rider/production/r170/README.md) records source-only save/cache/reload corrections and remaining export/dependency/DDS gates. No new installation or game launch.


**RETIRED 2026-11-26 (Claude): no longer installed.** The last installed build, 0.1.4 from Sol's
DDS loader work (journal 2026-10-21 16:26), still pinned Preview `3655b786` and refused at every
startup once Preview moved on (FWP-D2-05), so it drew nothing and only logged an error. Repinning
would re-activate the R138 bank the author rejected, so the folder was moved, byte-verified, to
`BepInEx/plugins_archive/ByzantineBorderRiderActions.retired.20261126-161234` (180 files). Its
config file stays in `BepInEx/config`. Receipt and restore command:
[runtime/game_install/retirements/20261126-161234-retire.json](../game_install/retirements/20261126-161234-retire.json).
AbiCheck after the move: PASS, 33 assemblies on SE 2.14.6. The silent G0 launch of 16:14 shows no
Border Rider error. The R164 correction stays source-only until its full corrected export.
The history below is unchanged.

**FAILED author game review on 2026-10-09; still installed as the captured failed build.**
The author observed doubled/flickering shooting riders, missing horse/shield
variants, spear penetration through the horse, and shooting instead of ordered
lance pursuit. [Incident and reopened scope](incident_20261009/README.md).
The historical receipt below describes deployment, not acceptance.

Version 0.1.0 was installed
on 2026-10-09 at 20:18:57 UTC, from source commit
`454b13355089c70b82a6899b93e012ba3525fbb0`.

The installed component is
`BepInEx/plugins/ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll`.
SHA-256: `11b793a30087b218b85655132e94b469e24df48b6c81bffe0c123fbf4ece4b51`.
[Installation receipt](evidence/installed-2026-10-09.json) records every deployed
file, source, dependency hashes and rollback. The original staging receipts and
logs remain in `_work/stage_20261009_r138_base`; the tracked evidence copies
below retain their exact bytes.

This installs the 29-action **Bay horse / Chi-Rho shield base bank**, with native
directional routing, separate horse/rider clocks, selected and relaxed spear
idles, spear lift, riding, standing/moving bow, lance attacks, cheer and both
approved falls. Source model, motion, hands, equipment and cloth were preserved.
Only exact saved Border Riders and their armed paired editor ghost receive this
art. Preview, Units, other plugins, configs, balance and audio were not replaced.

Six horse coats, the remaining shield patterns, disease death without blood and
the separate automatic melee-priority hybrid controller remain open. Native
Horse Archer gameplay is still the baseline. The existing saved variant
selectors remain intact, but this art bank does not display all their variants.

Verification:

- [Committed asset/contract checks](evidence/committed-assets-checks-2026-10-09.txt):
  25,990 assertions, including actual installed member contracts and simulated
  native selectors.
- [Production lifecycle checks](evidence/committed-lifecycle-checks-2026-10-09.txt):
  34 checks through actual Awake and persistent-driver initialization. Unity,
  MonoMod dispatch and the native unit store are named test boundaries; live
  activation and appearance remain unverified.
- [Committed build](evidence/committed-build-2026-10-09.txt): no warnings/errors.
  [Dependency currency](evidence/dependency-install-2026-10-09.json): official
  Script Extender 2.14.1 matches the installed dependency at deployment.
- [Whole installed ABI](evidence/whole-install-abi-2026-10-09.json): 25 assemblies,
  zero broken plugins/errors, five pre-existing warnings.
  [Plugin graph](evidence/installed-plugin-graph-2026-10-09.txt): both checks pass.
- Closed-game install lock, complete-folder atomic publish and rollback receipt;
  all 4,256 protected other files remained byte-identical. No game was launched.

Author review checklist:

1. Place a Border Rider in the editor; check its placement preview, all facings,
   team colours, selected and relaxed idles. Ride, stop and deselect to check the
   spear lift and its join to relaxed idle.
2. Shoot while stationary and moving, including side and rear targets. Check
   rider/horse alignment, bow bending, shield, cape and saddle-mounted bow case.
3. Fight in melee at low, level and raised targets. Check the complete lance
   windup/thrust/recovery and grounded equipment after melee and arrow deaths.
4. Compare an ordinary Horse Archer alongside it; check save/load and owner
   changes. Source/fixture/build/install success is not live acceptance.

Rollback is limited to this component: with the game closed and install lock
held, move only `BepInEx/plugins/ByzantineBorderRiderActions` into the receipt's
backup directory, then run the whole-install AbiCheck. Do not restore or replace
other sessions' plugins or configs.
