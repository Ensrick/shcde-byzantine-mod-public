# Hoplite separation route (2026-09-26)

The Hoplite must be an additional unit whose native behaviour is carried by a Pikeman. A carrier type is not a unit identity: testing `CHIMP_TYPE_PIKEMAN` alone will also change ordinary Pikemen. Every visual, voice, balance, selection and recruitment change must therefore require an exact Hoplite identity.

## Current state

- **The unsafe installed v0.1.3 preview was rolled back on 2026-09-26.** `installed.json` now records `installed: false` and a recoverable 28-file backup. The old install drew Byzantine art over whole native carrier types and did not meet the no-overwrite requirement. Do not use its past screenshots as evidence of a separate unit.
- **Source v0.1.5 has an editor-only Hoplite identity route.** `HoplitePlacement` arms the native Pikeman editor mapper only through the custom Hoplite button, tags the synchronously created Pikeman by `r_GlobalId`, and persists those IDs under `ByzantinePreview.Hoplite`. `SpriteSwap` binds a live renderer to the unit ID, rechecks its global ID and native Pikeman type, and applies private Hoplite art only to that exact tag. The editor placement ghost uses the armed custom button, because a ghost has no unit ID. This source is not yet installed or live-tested. Native Pikeman placement remains untagged.
- **Other preview carriers are withheld in source v0.1.5.** The plugin defaults them off and refuses to enable a carrier-wide swap even if an old config says true. Only an exact tagged Hoplite can receive private art. An atlas folder by itself never enables a unit.
- **The Hoplite is not yet a recruitable gameplay unit.** There is no paid Hoplite purchase route, Garrison command, separate balance profile, or selected-unit detail panel in this plugin. Old Lua `Unit_CreateLocal` test hotkeys are excluded from the safe install and were never an exact-identity proof.
- **Private Hoplite voice routing is built and offline-checked, but not live-tested.** The 26 `Hoplite_*.wav` carrier recordings and custom `Hoplite_Recruit1.wav` are packed into a private DAT; no `Pike_*.wav` is installed over stock speech. There is no victory voice line. `Hoplite_M5.wav` is the long-distance move response. The editor-only placement route queues the recruit bark; paid Garrison recruitment still needs a completion callback. If the sibling Ranger/Hobilar mod owns the same native speech entry points, this plugin leaves its own voice hooks disabled rather than risking a conflicting detour. See `HOPLITE_AUDIO.md`.

## Path to a complete separate unit

1. **Establish the safety baseline.** The file-wide v0.1.3 preview has been rolled back and the source fail-closed gate has passed offline checks. Finish the Hoplite team-colour atlas and install only the exact-unit v0.1.5 preview when its manifest checks pass. Then QA in-game with an ordinary Pikeman beside it.
2. **Prove editor identity and art.** Test one Hoplite placed through its custom editor button beside one native Pikeman; both keep their art before and after save/load, deletion, slot reuse, player-colour changes and leaving the Units tab. Missing/incomplete private atlases must retain native art, and another mod's already-changed sprite must not be overwritten.
3. **Add Garrison recruitment.** Bind the exact Imperial Garrison building identity and one of the eight native Bedouin-style panel commands to a paid Hoplite purchase. Use an audited native Pikeman reservation/purchase path with Hoplite cost (spear, leather armour, gold as specified), tag the reserved unit by global ID in the same transaction, and save the identity. Ordinary Pikeman recruitment must use the original path and costs. Test affordability queries, insufficient goods, multiple purchases, save/load and production transitions.
4. **Route each unit-facing service by the same tag.** Add exact-tag Hoplite stats (health, damage, speed and arrow resistance), selected-unit name/portrait/icon, double-click/formation policy where needed, and private art. Preserve native Pikeman values, damage, speed, selection and visuals. Unit changes or death must not transfer the tag to a recycled engine slot.
5. **Wire speech privately.** Reuse or interoperate with the Ranger/Hobilar variant voice route: resolve the speaking native unit before the asynchronous queue, route mapped Pikeman events to private Hoplite clips only for tagged Hoplites, and play `Hoplite_Recruit1.wav` once for a confirmed Hoplite purchase. The three recorded ladder clips need a custom Hoplite ladder event because the native Pikeman table points to `Spear_Ladder`. Ordinary Pikemen keep native WAVs; no victory bark. Test mixed Hoplite/Pikeman selection and orders, M5 long moves, mute/pause, save/load, and coexistence with the Ranger/Hobilar mod.

The sibling `ranger-sprite-prototype` supplies proven patterns: `runtime/VariantIdentities.cs` stores typed variant keys by global unit ID; `runtime-research/PrivateSpriteRuntime.cs` binds private sprite atlases to exact Ranger/Hobilar predicates without changing native atlas arrays; `runtime-research/NativeRangerRecruitment.cs` and `NativeHobilarRecruitment.cs` preserve native purchase accounting while tagging paid reservations; `runtime/VariantVoiceTable.cs` and `RangerAudioRuntime.cs` provide per-variant voice banks; `runtime/UnitVariants.cs` registers distinct units. Adapt those patterns to a stable Hoplite key such as `byzantine:hoplite` rather than duplicating unscoped carrier hooks.

## Minimum acceptance checks before calling it separate

| Surface | Required result |
| --- | --- |
| Editor | Custom Hoplite button places tagged Hoplite; native Pikeman button places ordinary Pikeman. |
| Art/team colour | Only Hoplite gets Hoplite frames and subdued team mask; ordinary Pikeman keeps native frame and colour. |
| Recruitment | Exact Garrison command charges Hoplite cost and tags one paid unit; normal Barracks Pikeman order retains stock cost and unit. |
| Gameplay | Hoplite profile changes only the tagged unit; mixed Hoplite/Pikeman squad preserves each unit's own stats and behaviour. |
| Voice | Hoplite uses private Greek bank; ordinary Pikeman uses native Pike bank in the same mixed selection; recruit line fires once, no victory line. |
| Persistence/lifecycle | Identities survive save/load; delete/reuse, transformation and pooled renderers cannot transfer a Hoplite look, voice or stats to a native unit. |
| Compatibility | Ranger/Hobilar and Hoplite private sprite/voice hooks coexist with both mods enabled; no broad GM or speech-file replacement. |

These are implementation and QA gates, not claims that the current preview passes them. No game process was launched for this audit.
