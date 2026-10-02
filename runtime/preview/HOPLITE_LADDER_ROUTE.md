# Hoplite ladder-climb route

On 2026-10-01, enabling the config alone failed in the author's game test. The
session log confirmed the complete atlas and native hooks loaded, but Enabled
mode did not log permission or climb callbacks. Investigation found that both
callbacks added one to the native unit ID before checking its API pointer and
saved identity. The API already skips reserved record zero internally; the extra
one selected the next soldier, so the pointer guard always rejected the Hoplite.

The corrected callbacks use the native ID unchanged, reject reserved ID zero,
and log three separately capped milestones in Enabled mode: permission granted,
native climb reached, and private sprite selected. The pre-fix callback fails
the first permission assertion in the [native fixture](ladder-checks/README.md).
The corrected callback passes, including native ascent and descent in all eight
facings and all 96 private slots. Ordinary Pikemen remain denied. Live order
dispatch and visual alignment have not been verified by the fixture.

See [config enable receipt](hoplite_ladder_enabled.json) and
[runtime correction receipt](hoplite_ladder_fix.json) for backups and installed hashes.

The sections below record the implementation evidence and original candidate
test procedure. `Off` remains the source default for a fresh configuration.

## Evidence for the current game build

This is static evidence for `CrusaderDE.dll` SHA-256
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
Recheck the binary before using any RVA in a later implementation.

- The native permission lookup `FUN_180181E00` (RVA `0x181E00`) reads a 90-unit row from the
  class table at RVA `0x32BC48`. Class 1 starts at `0x32BDB0` and is the ladder-connection
  permission. Direct read of that row gives Pikeman type 25 = **0**; Archer 22, Spearman 24,
  Maceman 26, and Bedouin Skirmisher 82 = **1**. The decompiled lookup takes the unit-manager
  pointer, unit index, and connection class. The path code calls this lookup before selecting a
  connection; see `CARRIER_ARCHER.md` and `CARRIER_SKIRMISHER.md` for the traced class-1 path.
- When a permitted unit reaches a ladder, `FUN_1801988F0` (RVA `0x1988F0`) saves its previous
  state and sets state **104** and the ladder's facing. The common unit loop then calls
  `FUN_18019AB10` (RVA `0x19AB10`) while the ladder connection is active. That shared routine
  advances the height and writes the requested body image. It uses 12 phases, 8 updates each,
  for 96 updates per rung, including reverse phase order for descent. For a base group of
  `0x379`, the managed sprite slots are `888 + 8*(phase-1) + facing`, hence 888-983.
- Archer and Skirmisher handlers set their sprite group to `0x379` in state 104. PikemanUpdate
  (RVA `0x145030`) has **no state-104 case** and never selects that group. Pikeman has no
  native climb sprites. Its slots 888-983 already belong to its **arrow-death** sequence.
  Therefore adding images to the normal Pikeman atlas cannot make the Pikeman climb, and
  replacing those slots would break death.
- The current preview already binds a renderer to a unit ID via `OnUnitUnityVisualSpawn`,
  checks Pikeman type and the saved Hoplite **global ID** under the engine lock, and swaps art
  after `SpriteMapping.SetBodySprite`. A private Hoplite climb atlas can reuse that exact-identity
  boundary. `OnUnitAIStateChange` is not a reliable entry signal here: in Script Extender 2.8.0
  it instruments writes in each unit's update function, while the shared ladder-start function
  writes state 104 outside PikemanUpdate.

## Smallest candidate implementation

1. Resolve and fingerprint the native permission lookup for the running DLL. Detour only
   class-1 queries for a **live, exact-tagged Hoplite** whose slot still contains a Pikeman with
   the saved global ID; return the same allowed value as native Spearman. Call the original
   lookup for every other query. Do **not** alter the global permission table or temporarily
   change `r_UnitChimp`, because either would affect ordinary Pikemen or other systems.
2. At the shared ladder update, before its image calculation, supply that same exact Hoplite's
   `r_SpriteAnimationGroup = 0x379` and sprite mode 0 **only while its native state is 104 and
   a live ladder connection is present**. The game should still own route selection, rung
   movement, height, facing, descent, and return to its saved state. The decompiler's call site
   elides one argument to `FUN_18019AB10`; verify its machine-level ABI and hook lifetime
   before writing any native detour. Do not use the managed AI-state event as a substitute.
3. Render a separate 12-phase × 8-facing Hoplite climb atlas. Stow his spear and attach his
   oval shield to the **back**, checking its orientation and all hand/leg clearances in eight
   facings. `art/shared_motions/data/ladder.json` provides a body-motion starting point, but
   its current outfit wrappers belong to the Vanguard and Sentinel; their shield placement
   must not be copied blindly onto the Hoplite. Maintain the native projected-ground pivot
   and the shared ladder's per-rung screen offset.
4. In the existing `SetBodySprite` hook, call stock first, then select the private climb frame
   only for file 40, an exact-tagged Hoplite, **state 104**, and the expected 888-983 slot.
   Select phase/facing from the requested slot. The state guard is essential because the same
   numeric range is the Pikeman's arrow-death art. Preserve colour, clipping, transparency and
   stock behaviour for all ordinary Pikemen. Include state in the renderer binding refresh,
   since a state change can occur without a new image request. On exit, deletion, identity
   change, mod disable, or a failed hook, restore the native frame and group/mode as needed.
5. Treat ladder destruction separately. The shared routine sets state **112** when the ladder
   disappears; Pikeman state 112 currently uses its generic 24-phase backward fall. Check that
   transition in play before deciding whether a private eight-phase ladder-fall visual is
   necessary. Do not overwrite Pikeman death slots or claim this case is solved by the climb art.

## Required proof before integrating

First make a read-only trace for **one tagged Hoplite and one ordinary Pikeman** given the same
ladder order. Record class-1 lookup inputs and results; each unit's global ID, type, state,
sprite group/mode/image, facing, ladder connection, rung tick, height, and managed image request.
The tagged unit must enter 104, request the 12×8 climb sequence and move one rung; the ordinary
Pikeman must retain native routing and art. Then check upward/downward climbing, destroyed
ladder/state 112, reaching the wall top, interruption by an order/death, eight camera facings,
save/load, pooled renderers, and config-off rollback. Test a null/unknown identity and a changed
DLL hash as fail-closed cases. None of this has been run; the implementation remains a design
candidate until these checks and the author's in-game visual review pass.

## Current candidate and activation gate

The art candidate lives at
`art/hoplite/sprites/candidates/ladder/out/units/Hoplite/body_pikeman_ladder`.
Its reproducible headless runner and 96-frame review sheet are described in
`art/hoplite/sprites/candidates/ladder/README.md`. The renderer hook loads it
as a **private** file and selects slot `nativeSlot - 888` only for an
exact-tagged, live Hoplite in state 104 with a current ladder connection.
Pikeman arrow-death slots 888–983 are left intact.

The source route checks the complete game DLL SHA-256, the permission and
shared-update entry hashes, Script Extender unit/manager field offsets, an
unmodified live hook prologue, manager-pointer/slot equality, native Pikeman
type and the saved Hoplite global ID. `Trace` forwards the original native
result and update unchanged. `Enabled` may only arm if the 96-frame private
atlas passes the loader's complete coverage check. Both hooks are removed or
left in forwarding mode if setup fails. The shared update sets the ladder
sprite base and mode for the exact Hoplite while it is climbing and restores
the previous base/mode if the native update exits state 104.

Run `py -3.13 -B runtime/preview/tools/check_hoplite_ladder_binary.py`,
`dotnet build runtime/preview/ByzantinePreview.csproj -c Release`, and
`dotnet run -c Release --project runtime/preview/checks/PreviewChecks.csproj`
before staging. The offline checks do not prove route selection or in-game
visual alignment. First use `LadderMode=Trace` during a user-launched game
to compare a tagged Hoplite, stock Pikeman and a native climber. Then test
`Enabled` only in a reversible local build with one unit, including ascent,
descent, wall-top exit, ladder destruction/state 112, interruption, save/load,
all eight facings and config-off rollback. A live crash or routing mismatch
means return to `Off` and remove the candidate package.

The source facts above come from `art/hoplite/CARRIER_PIKEMAN.md`,
`art/hoplite/CARRIER_ARCHER.md`, `art/hoplite/CARRIER_SKIRMISHER.md`, the installed DLL named
above, `runtime/preview/src/HoplitePlacement.cs`, `runtime/preview/src/SpriteSwap.cs`, and the
Script Extender 2.8.0 source in the sibling `ranger-sprite-prototype/vendor/runtime-research`.
