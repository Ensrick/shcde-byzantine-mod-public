# Hoplite separation route (2026-09-26)

The Hoplite must be an additional unit whose native behaviour is carried by a Pikeman. A carrier type is not a unit identity: testing `CHIMP_TYPE_PIKEMAN` alone will also change ordinary Pikemen. Every visual, voice, balance, selection and recruitment change must therefore require an exact Hoplite identity.

## Current state

- **Installed v0.1.3 is a file-wide art preview.** `installed.json` records version `0.1.3`; the live `ByzantinePreview.cfg` has `Enabled=true` and every unit switch enabled. That version draws Hoplite art over every Pikeman and other Byzantine art over every corresponding carrier. It does not meet the no-overwrite requirement. Do not use the installed preview as evidence of a separate unit.
- **Source v0.1.4 has an editor-only Hoplite identity route.** `HoplitePlacement` arms the native Pikeman editor mapper only through the custom Hoplite button, tags the synchronously created Pikeman by `r_GlobalId`, and persists those IDs under `ByzantinePreview.Hoplite`. `SpriteSwap` binds a live renderer to the unit ID, rechecks its global ID and native Pikeman type, and applies private Hoplite art only to that exact tag. The editor placement ghost uses the armed custom button, because a ghost has no unit ID. This is source-only until installed and tested. Native Pikeman placement remains untagged.
- **Other preview units still use file-wide swaps in source.** `PreviewPlugin` says so explicitly, and `SpriteSwap` has its exact-identity branch only for Hoplite. A fail-closed gate should keep those carriers on native art until each has its own typed identity and render binding. Do not enable a full preview install by default simply because the atlas folders exist.
- **The preview is visual, not a recruitable gameplay unit.** There is no Hoplite purchase route, Garrison command, separate balance profile, selected-unit detail panel, or speech hook in `runtime/preview/src`. `Scripts/init.lua` hotkeys call `Unit_CreateLocal` with bare Pikeman IDs and do not tag a Hoplite; their `Hoplites` label is only a preview label and should not be used for a separation acceptance test.
- **Voice assets are not routing.** The 26 `Hoplite_*.wav` carrier recordings and custom `Hoplite_Recruit1.wav` must stay in a private bank. The installed `Pike_*.wav` files and ordinary Pikeman speech must remain untouched. There is no victory voice line. `Hoplite_M5.wav` is the long-distance move response; recruitment needs a Hoplite-only callback. The sibling Ranger/Hobilar mod already hooks the native speech path, so a second independent detour at the same address needs coordination or a shared registry and explicit coexistence testing.

## Path to a complete separate unit

1. **Establish the safety baseline.** Replace or disable the installed file-wide v0.1.3 preview before judging vanilla coexistence. Finish the pending source fail-closed gate for untagged carriers. Build and run offline checks without launching the game. Stage the author's current voice and team-colour changes in one Hoplite-only build, then QA them separately in-game.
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
