# Script Extender requests (DRAFT, not posted)

Draft for Rawra (gitlab.com/rawra-stronghold-crusader/shcde-script-extender). Not posted anywhere:
the lead is asking the author first. Checked against SE 2.12.0 (tag v2.12.0, installed build
2.12.0+58be076) and CrusaderDE.dll SHA-256 FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2.
RVAs are for that DLL; "DEC" lines are a Ghidra decompile of it.

## 1. Add an OnUnitTakeFireDamage event

**Symptom.** A plugin cannot change the fire damage one unit takes. Standing in fire (pitch,
burning ground, spreading fire, Fire Thrower flames, oil fires) is set per unit type only.

**Evidence.**
- `c_game_unit_take_fire_damage` (BulkUnitDetours.cs:126-135, pattern `41 8B C8 D1 E9`, RVA
  0x1924B0 in FUN_180192400) sets R8 from `GetFireDamageInternal(chimpType)` and raises no event.
- Every burn goes through FUN_180192400: its only call is at RVA 0x9E07B in FUN_18009e030, which the
  fire object's tick FUN_180099420 calls for each unit on the burning tile.
- The hook's context already captures every register (`volatileRegs = new ContextHookOptions()`,
  whose default `Registers` is `All`).
  - RBX = unit manager + 0x490 x unit ID, so the unit's record is RBX + 0x65C.
  - R9 = the unit's type, R10 = the fire's owner, R11 = the native half-damage flag.

**Request.** Raise a Pre event from that hook and write its Damage back to R8.
- The event carries `DamagedUnitId`, `DamagedUnitType`, `SourcePlayerId`, `HalfDamage` and a
  mutable `Damage`, which starts at the table value.
- The unit ID is (RBX - manager) / 0x490. It is safe to check that `TryGetUnitById` returns
  RBX + 0x65C.
- Our plugin (ByzantineUnits 0.1.28+) currently hooks the HP subtraction at RVA 0x1924DC itself and
  would switch to the event.

## 2. OnUnitHealByBedouinHealer: HealerUnitId is always 0

**Evidence.** UnitHealByBedouinHealerEventArgs.cs:16 reads `HealerUnitId = HealerUnitId;`, which
assigns the property to itself. The hook passes the right value: BulkUnitDetours.cs:144 reads it
from `CurrentContextUnitValueVA`.

**Request.** `HealerUnitId = healerUnitId;`

## 3. A power's area damage bypasses every damage event

**Evidence.** The player-power dispatcher FUN_1800cd630, case 0 (DEC:118751; which power this is
in game is [unverified], possibly the Crusader Extreme arrow volley), calls FUN_1800dd6c0 with
radius 6 and 6000 damage.
- FUN_1800dd6c0 subtracts the damage from unit HP (+0x3C4) directly (DEC:128308).
- Neither `OnUnitTakeProjectileDamage` nor `OnUnitTakeProjectileDamageEx` fires, so a resistance
  applied through those events misses it.
- Case 7 (DEC:118801) calls the same FUN_1800dd6c0 with radius 9 and 18000 damage.

**Request.** An event, or a hookable call, for that per-unit HP subtraction: the unit ID, the
amount, the power and the caster's player.
