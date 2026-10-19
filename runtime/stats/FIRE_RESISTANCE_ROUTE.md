# Byzantine fire resistance: source-only route

> **2026-10-19 status update:** the 2026-09-27 research below is historical. Current owned `FireDamageHook` already implements a guarded exact-victim post-half seam for Siphoner resistance and the optional Icon Bearer burn aura; this scope does not require the proposed new SE event below. General roster factors remain unapproved (queue D7), and named fire-source/live managed-hook acceptance remains unverified. The existing native fixture coverage gap is corrected with 57 isolated cases; managed policies are explicitly simulated. See [current P-08 evidence](../../docs/issues/fire-resistance-20261019/REPORT.md). No production or installed change is claimed.

## Historical research (2026-09-27)

Status: research and proposed implementation, **not active in the game**. No carrier fire table, installed plugin, or game file was changed for this note. The observations below are from the local installed game and the checked-out Script Extender/Tweaker sources on 2026-09-27.

## What the existing fire table can and cannot do

The installed `BepInEx/config/CrusaderDETweaker/DamageMatrices/CrusaderDETweaker_UnitFireDamage.csv` has one `Fire` column and native `eChimps` defender rows. Ordinary Swordsmen, Pikemen, Macemen and most troops each have `100`; the configured global `UnitFireDamageTakenMultiplier` is `1`. Tweaker's `UnitFireDamageMatrixLoader` applies each row through `GameUnitManagerAPI.SetFireDamage(eChimps, int)`. The Script Extender keeps those values in a `ManagedDictionary<eChimps, int>` and uses them in `BulkUnitDetours.c_game_unit_take_fire_damage`.

The table has no custom global-unit ID or Varangian loadout dimension. Hoplites use the Pikeman carrier; Varangians use the Swordsman carrier. Changing those CSV rows would also alter ordinary Pikemen or Swordsmen. This project must leave all carrier rows alone and apply a Byzantine-only multiplier at the moment the **identified live unit** receives a fire hit.

## Exact victim is available at the existing native hook

The local `CrusaderDE.dll` SHA-256 is `FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`. A read-only Capstone scan found the Script Extender's unique hook signature `41 8B C8 D1 E9` at file offset `0x1918B0`; these are file offsets for this DLL, not portable RVAs.

Disassembly at `0x191800` shows the fire-damage function takes `RCX = GameUnitManager`, `EDX = unit ID`, then calculates `RBX = RCX + EDX * 0x490` before reading the victim's native type at `[RBX+0x6E6]`. The extender's `GameUnitManager` has a `GameUnitArray` at offset `0x65C`; its `GameUnit` record size is `0x490`, and `GameUnit.r_UnitChimp` is at `0x8A`. Thus `RBX+0x65C` is the victim record, `[RBX+0x6F0]` its `r_GlobalId` (`0x65C+0x94`), and `[RBX+0xA20]` its `r_CurrentHealth` (`0x65C+0x3C4`). At `0x1918DC` the function reads and subtracts from that health field. The only direct relative call found to this function in the DLL was at file offset `0x9D47B`, from a routine iterating a linked list of unit IDs; this does not by itself prove every source of fire uses the routine.

At the hook, the extender currently reads `R9` as the native type, replaces `R8` with that type's configured fire amount, and exposes **no** victim-specific fire event. After the hook, native code copies `R8` to `ECX`, halves it when the saved `R11` argument is nonzero, and subtracts it from the victim's HP. An exact-ID event should edit the base `R8` amount **once, before** that native half-damage branch. The hook currently saves only volatile registers; its context options would need to include `RBX` to expose the victim reliably. `EDX` must not be read as the unit ID at the hook because the special-unit branch above it can overwrite EDX.

## Proposed Script Extender event and Byzantine subscriber

Extend the **existing** SE fire context hook, rather than placing a second detour over the same bytes. After the existing `GetFireDamageInternal(nativeType)` lookup, derive the unit ID from `RBX`, the manager base and the `0x490` stride. Check that it lies in live slot range `1..9999`, that `TryGetUnitById` resolves to `RBX+0x65C`, and that the record's live type matches `R9`. Raise `OnUnitTakeFireDamage` in Pre phase with at least:

- `DamagedUnitId`, `DamagedUnitGlobalId`, `DamagedUnitType`, and a mutable `Damage` initialized to the current **Tweaker/SE-configured native fire amount**.
- Optional diagnostic `NativeHalfDamageFlag` from `R11`; subscribers must not halve again. The native `R8` argument copied to `R10` appears to be a source-player ID because native code compares it with the victim's player ID, but expose it as a documented source field only after a live trace confirms its meaning. There is no source unit ID at this hook.

On return, accept only a bounded nonnegative integer and write it to `R8`; a positive Byzantine factor should normally clamp to at least `1` so the unit is resistant, not accidentally immune. Because this hook runs before HP subtraction, no after-the-fact healing or polling is needed. Retain the current native type lookup and unmodified value if there are no subscribers or any validation fails. Define subscriber ordering so Tweaker's startup fire-table/global multiplier is already reflected in the base amount, and so other Pre subscribers can compose without applying the same multiplier twice.

Each Byzantine owner plugin should subscribe only for its own variants. Under the engine lock, validate the live slot, its **current** global ID, alive state, native carrier, and the saved Byzantine tag/loadout from `HoplitePlacement` or `UnitPlacement`. Fail closed for recycled slots, missing tags, wrong carrier, load/unload transitions and multiplayer. For a valid unit, multiply the supplied base damage by the variant's fire-taken factor (rounded consistently). Leave ordinary Pikemen, Swordsmen, Fire Throwers, and every other untagged native unit untouched. Store the factors alongside the modded-unit stats profile; Tweaker's native CSV remains the configured baseline.

`OnSpawnFire` does not solve victim resistance: it carries source player, tile, elevation and spread radius, but no damaged unit. `OnUnitTakeProjectileDamageEx` has a victim ID and mutable damage for projectile hits; it does not prove that standing in flames, pitch/oil, or Fire Thrower attacks pass through that projectile path. Treat direct projectile impact and persistent fire exposure as separate paths until traced.

## Candidate tuning, subject to game QA

Use a relative multiplier so a configured carrier fire value of `200`, for example, remains authoritative and a `0.75` Byzantine profile receives `150` before the native half-damage flag. A first-pass profile could be `0.85` for most Byzantine troops, `0.75` for shielded Varangians, and `0.85` for the exposed two-handed axe Varangian. The Fire Siphoner may merit a lower factor later, after its own fire mechanics are verified. These are **source-only candidates**, not applied values.

With the current local `100` fire baseline, stock Swordsman `25,000` HP survives `ceil(25,000/100)=250` full-damage fire applications. At the proposed `32,000` HP, a Varangian at `75` survives `ceil(32,000/75)=427` applications (`1.71x` the Swordsman's count); the great-axe variant at `85` survives `ceil(32,000/85)=377` (`1.51x`). If the native half-damage flag is set, all these hit counts nearly double; their ratios stay similar. This is **fire-call arithmetic only**, not measured time under burning terrain. It also depends on the HP profile being activated; current custom HP is not yet active.

## Validation gates before activation

1. In a controlled live test, log the victim's ID/global ID, native type, tagged variant, base `R8`, half-damage flag, and HP before/after for one hit each from Fire Thrower flames, ignited pitch/oil, and a persistent fire tile. Confirm whether each arrives at this hook, whether any initial explosion/projectile hit takes a separate damage path, and how often fire applies damage. Do not infer source type solely from `OnSpawnFire`.
2. With Tweaker fire CSV at `100` and a non-`1` global multiplier, compare ordinary Swordsman/Pikeman controls against custom Varangian/Hoplite targets of the same carrier. Confirm stock HP losses and fire kill counts are unchanged and custom losses follow the selected factor once, including the half-damage branch.
3. Repeat across save/load, wounded units, unit deletion/reuse, editor placement and paid Garrison spawn. In multiplayer the Byzantine subscriber must remain disabled until multiplayer identity/save synchronization is proven.
4. Verify event registration and unregistration, hook signature/build hash, and ordering with other Script Extender subscribers. If the signature or pointer validation fails, disable only the new resistance route and preserve vanilla fire behavior.

Relevant local sources: `shcde-script-extender/src/SHCDESE.BepInEx/Detours/BulkUnitDetours.cs` (fire hook), `API/GameUnitManagerAPI.cs` (native-type fire table), `Interop/GameUnitManager.cs` and `Interop/GameUnit.cs` (record layout), `EventAPI/ProjectileR3EventHooks.cs` and `EventAPI/Projectiles/SpawnFireEventArgs.cs` (spawn event); `crusader-de-tweaker-sync/Config/DamageMatrix/UnitFireDamage/UnitFireDamageMatrixLoader.cs` and `Config/BepInEx/Systems/FireAndHealMultipliersConfig.cs` (configuration).
