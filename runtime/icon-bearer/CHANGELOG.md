# Byzantine Icon Bearer controller

## 0.1.0 (2026-10-07)

- PROPOSED: replace the Healer controller only for alive, exact-tagged Icon Bearers
  with the native Swordsman controller; enable their per-unit melee targeting
  flag. Leave stock Healers and the shared unit tables unchanged.
- Walk at Crossbowman speed by default. Select the existing approved sprint
  only when the effective speed tier is faster than the live Crossbowman tier.
- Render R94 thrust and R85W cut into two private 64-phase, eight-facing banks;
  preserve the existing R96 noncombat atlas and 3D-approved source scenes.
- Native-code checks cover healing exclusion, ordinary Healer preservation,
  real melee acquisition/state entry, both attacks, facing, cycle resets,
  stale IDs, death, multiplayer, and detour removal. Live acceptance pending.
