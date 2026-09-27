# Changelog: Byzantine units (runtime/units)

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
