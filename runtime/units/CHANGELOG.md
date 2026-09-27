# Changelog: Byzantine units (runtime/units)

## 0.1.2 (2026-09-26)

- Cataphract art picked up (carrier-measure's partial atlas, 3 pages, 1,184 frames + 512
  in-betweens): walk, gallop, idle, celebrate and melee complete for both Knight families (mace and
  lance); the shared deaths 1440-1823 keep the native frames. Its editor button is now enabled. No
  code change. Dry run only; not installed, not tested in game.

## 0.1.1 (2026-09-26)

- Editor buttons: a two-line name (Fire Siphoner, Icon Bearer, the Varangian loadouts) gets a
  22 px picture instead of 26 px, so both lines fit in the 50 px button. Not installed, not tested
  in game.

## 0.1.0 (2026-09-26)

- New plugin `ByzantineUnits`, separate from ByzantinePreview: exact-identity Map Editor route
  (StartMapperItem/PlaceMapperItem detours and `OnUnitCreate` tagging by `r_GlobalId`), saved under
  `ByzantineUnits.Identities`, and a SetBodySprite hook that draws only on tagged units.
- Eight editor buttons in a collapsible "Byzantine" group on the troop tabs: Vanguard, Sentinel,
  Fire Siphoner, Cataphract, Icon Bearer and the Varangian's Danish axe, sword and shield, and
  one-hand axe loadouts.
- Art ready at this version: Vanguard, Sentinel, Fire Siphoner and all three Varangian loadouts.
  The Cataphract and Icon Bearer buttons stay disabled until their atlases exist.
- install.ps1 with `-DryRun`, rollback.ps1, offline checks (132 passed). Built and offline-checked
  only; not installed, not tested in game.
