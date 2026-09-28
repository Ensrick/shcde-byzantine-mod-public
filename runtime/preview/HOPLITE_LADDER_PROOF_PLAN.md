# Hoplite ladder route: static audit and proof gates

This note supplements `HOPLITE_LADDER_ROUTE.md`. It records static evidence
from the installed game and the B4 art candidate. A source-only native detour,
private 96-slot atlas, and renderer guard now exist. They are **off by default,
not installed, and not game-tested**. The ordinary Pikeman must retain its
native permission and arrow-death sprites throughout any experiment.

## Verified against the installed binary

The installed `CrusaderDE.dll` at
`Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll`
has SHA-256
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`,
matching the carrier measurements. These are RVAs in that exact image, not
portable offsets.

| Function/site | Machine-level observation | Consequence |
|---|---|---|
| Permission lookup `0x181E00` | Entry uses `RCX` for the unit manager, `EDX` for the unit index, and `R8D` for the connection class; it returns the table value in `EAX`. The type load is `word [manager + index*0x490 + 0x6E6]`, equivalent to `GameUnit.r_UnitChimp` at +`0x8A`. | A later hook must verify this calling convention and the live slot before granting class 1. |
| Ladder start `0x1988F0` | Entry uses `RCX` for the manager and `EDX` for the index. Its class-1 path saves the previous state and writes 104. | Observe the transition; do not synthesize state 104 from managed code. |
| Shared ladder update `0x19AB10` | Entry reads both `RCX` (manager) and `EDX` (index). The common-loop call at `0x1841D6` receives `EDX` from the current-unit index loaded at `0x1841B9`. | The decompiler's one-argument call is incomplete; a one-argument detour would corrupt the call. |

The connection selector calls the permission lookup at `0xDF7BE` and
`0xDF915`. A separate caller at `0x182750` uses class 1 while checking a set
of selected units before a command. Its exact user-visible effect on a tagged
Pikeman has not been proven.
Returning permission for every class-1 query on a tagged unit may affect more
than route selection. Inspect and trace this caller before enabling the
candidate permission detour. The source candidate checks hook entry bytes,
targets, calling conventions, and field offsets against the running DLL and
Script Extender build. A hash mismatch disables only the ladder extension.

## Art boundary

`art/hoplite/actions/b4_ladder_climb/frames.json` is an offline 12-phase ×
8-facing candidate. Its native-pixel contact sheet shows the full oval shield
on the back and no spear in all 96 frames. `validation.json` reports no sampled
shield/body or shield/ladder triangle intersection and a maximum 4-degree
shield tilt. The sheet is from Blender Workbench, with the ladder hidden; it
does not prove game lighting, on-ladder alignment, ascent/descent ordering,
the sprite pivot, or top-of-wall appearance. There is no private lit runtime
atlas for these frames. A separate lit runtime atlas has since been rendered,
with all 96 private slots and eight facings, but its ladder alignment has not
been seen in game. Pikeman slots 888-983 hold arrow-death images, so the new
atlas is loaded privately and never placed in the stock Pikeman file.

## Next proof sequence

1. **Baseline trace, no behavior changes.** With a tagged Hoplite and an
   ordinary Pikeman given the same ladder order, record each class-1 lookup's
   caller, manager pointer, unit index, type, global ID, connection class,
   original result, and selected connection. Record state, group, mode, image,
   facing, connection identity, rung tick, and height at the start and end of
   the order. Confirm both retain the current native behavior. This trace is
   for the author to run; do not launch the game from the agent.
2. **Audit exact identity at the native boundary.** Establish how a native
   callback can query the saved Hoplite global-ID registry without a thread or
   lock hazard. Require a live Pikeman slot with the same global ID on every
   decision. Check slot reuse, deletion, map load, config disable, and null or
   unknown identity. Never change the permission table or `r_UnitChimp`.
3. **Prove both native hook sites without changing behavior.** Check all
   callers of `0x181E00`, especially `0x182750`; verify the shared-update
   call ABI and connection lifetime. Record the exact instruction spans and
   original-byte fingerprints before constructing a detour. An initial
   callback probe must always forward the original permission result and
   leave state and sprite fields untouched. Inspect its bounded trace for
   both units before considering a behavior change.
4. **Prepare a private atlas and renderer guard.** Render the B4 art at the
   preview's game lighting, native pivot, transparency, clipping, and eight
   facings. After the stock `SetBodySprite` call, choose that private frame
   only when file 40, the live exact Hoplite identity, state 104, and a
   888-983 image request all agree. Refresh on state/identity changes even
   without a new image. Restore the latest native frame when any guard fails.
   The existing `SpriteSwap.cs` needs this change; the native route must not be
   enabled without it.
5. **Coordinated behavior and rollback matrix.** Enable the exact-tagged
   permission and shared-update changes only with the private renderer guard
   ready. If the tagged unit fails to enter and advance state 104, stop; do
   not force state or movement from a managed event. In game, verify one rung up and down,
   reaching a wall top, ladder destruction and state 112, order/death
   interruption, all eight camera facings, save/load, renderer pooling, and
   config-off or hook-failure rollback. Compare the ordinary Pikeman alongside
   the tagged unit at each transition. Have the author review the visual
   result before treating the art or route as complete.

Until the live trace and QA gates pass, leave `[Hoplite] LadderMode=Off`. The
source route and B4 atlas are reviewable offline candidates, not a proven
in-game feature. State 112 ladder fall still needs separate visual review.
