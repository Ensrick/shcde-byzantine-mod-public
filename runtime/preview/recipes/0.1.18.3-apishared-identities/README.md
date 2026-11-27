# ByzantinePreview 0.1.18.3: APIShared exact identities (U-06, #86)

Built on 0.1.18.2 (`0f52e3e4`: PERF-02 prefetch and the 0.1.18.1 APIShared voice route) on branch
`claude/preview-01183-apishared-identities-20261127` (`6c81fc5b`); DLL `60AF9D20...` replaces `65256C0B...`.
Registers `byzantine:hoplite` (Pikeman) and `byzantine:border_rider` (Arab Horseman) as `ByzantinePreview`
identities when the loaded APIShared has `ModApiClient.UnitIdentities`; on the installed 0.73.4 nothing but a
startup probe and one log line runs. SetBodySprite stays on the private hook (broker measured about 33 ns slower).
Staged in one bundle with Units 0.1.77.2 and CataphractTest 0.1.1.2. Full record, measurements and checks:
`runtime/units/recipes/0.1.77.2-apishared-identities/README.md`.

The uninstalled 0.1.19 candidate is not carried forward in this step; it must later carry 0.1.18.1, 0.1.18.2 and
this change.
