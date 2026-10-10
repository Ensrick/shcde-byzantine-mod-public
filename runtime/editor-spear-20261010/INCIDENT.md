# E-03 / S-EDITOR-01 / GitHub#6 — October10 correction

**Installed, author QA pending.** Source `d0a2a57ec46e9cfb858ad1df465bb28cfd41a776`,
asset bundle2026.10.10.1. This is an asset version, not a Units plugin upgrade.

Author report October7: troop-placement spear tab outline differs from native
tabs and a red dot appears when selected. October10 clarification: upper-right
side of the shield, overlapping part of the spear tip.

## Actual evidence / findings

Stable baseline captured October10 at17:14:15 CDT: four installed PNGs, Units,
Garrison, SE, game managed DLL, audio configuration and251,548-byte session log.
Hashes are in `baseline/evidence.json`; PNGs are preserved here and in the install
backup. Original log/DLL/XAML/native crops and rejected draft are retained in the
ignored `_work/editor-spear-20261010/` evidence workspace.

| Finding | Evidence / confidence | Correction / remaining gap |
|---|---|---|
| Native selected border is a thicker neutral bevel; old tab uses thin gold line. | Fresh actual native crops and old active PNG; high confidence. | Continuous neutral inward edge, unchanged silhouette. Author compares style/thickness at actual game UI scale. |
| Brightness gate omits soft spear-tip pixels, recoloring them pink-red. | Actual old active pixel49,11 loses more than40% of its original green component while belonging to actual composited spear layer; reproduced. | Mask the complete production spear alpha layer, preserving its source color. This is a confirmed image defect at the reported location, not independent confirmation of the live dot's cause. |
| Old active has90 saturated red near-transparent fringe pixels. | Actual PNG scan; reproduced. Native loader premultiplies alpha. | Neutralize fringe RGB while preserving exact alpha. Contribution to visible live dot is unknown. |
| Native template binds four image states and contains no marker. | Installed XAML and installed `SetTabSprites` IL, exact DLL pins; high confidence for audited path. | Keep native style/control routing and callbacks byte-identical. Live Noesis/cache behavior remains author QA. |

The first center-boss explanation was incorrect: the source has no boss. The
draft center patch was rejected, never installed and is absent from the final
renderer. Native reference extraction initially failed in an old temporary
UnityPy environment; extraction succeeded using an isolated ignored dependency
directory. No extraction dependency or native pixel enters this bundle.

## Requirements / acceptance matrix

| Requirement | Current evidence | Live acceptance |
|---|---|---|
| Matching idle/hover/selected/disabled outline | All four complete assets inspected; inward normal1px, hover2px and selected3px source bevel. | Pending author native-tab comparison. |
| No selected red dot over tip | Actual old tip tint RED; complete gold tip GREEN; fringe90 ->0. | Pending author selection check, including mouse-away. |
| Preserve approved spear/shield and scale | Exact original60x70 alpha; original normal interior unchanged; no added boss. | Pending readability check at30x35 UI. |
| Preserve tab callbacks/stock tabs | Units0.1.60.3 and all other DLLs byte-identical. Actual bindings audited. | Pending Byzantine selection and return to stock tabs. |
| Survive later menu-art regeneration | Actual canonical `tab_art` reproduces every corrected PNG from committed original cutout. | Offline gate passed. |
| Preserve other art, Garrison, dialogue and audio policy | Protected full plugin/config inventory4440 files unchanged; explicit native/audio/DLL pins. | No changed runtime behavior claimed. |

## Gates, review and installation

`CHECKS.json`: old PNG fails pale outline/fringe/tip requirements; four new PNGs
pass size, alpha, hidden-RGB, source interior, complete tip and neutral-edge
checks. Wrong-sized input is refused. Actual native XAML's16 trigger combinations
and actual canonical builder are checked offline. No UI execution or native
call is stubbed into a claim of live acceptance.

Sol (ChatGPT Codex) performed the source/diff, actual-input, full four-state
visual and guarded-promotion review. This is a **self-audit**, not an independent
review. No native code, runtime hooks, save data, offsets or shared DLLs change.
The committed build, currency gate and whole-install/native ABI gates passed
before promotion. Fresh install currency is recorded in `CURRENCY.json`.

`INSTALL.json`: installed17:30:03 CDT; only four named PNGs replaced; backup
`BepInEx/plugins_archive/abi-migration-20261010-172931`;4440 unrelated files
unchanged. Whole-install result: **PASS:26 assemblies link against SE2.14.1.0;
5 warnings** (no broken plugins). Exact rollback dry run passes all four files;
the shared install lock is released. The game was not started or controlled.

Rollback uses `tools/abi/rollback_abi_migration.py --receipt
runtime/editor-spear-20261010/INSTALL.json` with the game closed.

Tracking publication now derives E-03's evidence/state from S-EDITOR-01 rather
than hardcoded initial-report text. The scoped editor evidence/QA regression
and four boundary/path/manual-note checks pass. The initial full publisher
suite was blocked by an unrelated X-MAMELUKE absolute-path evidence entry;
that safety refusal was retained. Only the owned E-03 managed section is
published/read back; no other owners' evidence is changed or published here.

Issue#6 and S-EDITOR-01 stay open/QA until the author confirms every visible
requirement on this installed bundle. Build/installation are not that verdict.
