# Hoplite ladder regression and native fixture

Run `dotnet run --project runtime/preview/ladder-checks/LadderChecks.csproj -c Release`.
This Windows test runs the production `HopliteLadderRoute` callbacks against
the installed, fingerprinted `CrusaderDE.dll` permission, macro routing, connection
selection/registration, climb entry and shared climb routines. It installs real
PolyHook inline detours and sets up one native ladder record in this
test process. It never launches the game, attaches to a game process, writes the
game DLL, or changes the installed mod/config.

BepInEx hosting, tick notification and saved identity storage are test doubles.
PolyHook and its native dependencies come from the installed Script Extender.
The unit API double reproduces the installed Script Extender's array contract:
its constructor starts at `manager.GameUnitArray + sizeof(GameUnit)`, skipping
reserved native record 0; `TryGetUnitById(id)` then indexes `id - 1`. Its pointer
is therefore `manager + 0x65C + id * 0x490`. The callback must use **id itself**.
The native common update loop begins at ID 1, and the permission routine reads
the type at `manager + id * 0x490 + 0x6E6`. This was verified against the installed
SE binary with ILSpy and the matching native decompilation, rather than inferred
from the zero-based indexing of a managed array.

The check covers the first and last live IDs, adjacent stock Pikemen, recycled
global IDs, dead tagged units, other connection classes, Trace forwarding,
and real native ascent/descent of one rung in all eight facings. It reproduces
Pikeman mode 0 rejecting the ladder despite permission, then verifies exact-tagged
mode reconciliation, native macro reachability, connection selection through the
inline permission hook, registration and native entry to state 104. It does not
force state 104 for this routing test. It checks native selection and wall-attack
approach helpers with no usable ladder, reset reconciliation, disposal restoration
and preservation of an explicit nonzero mode. It verifies
height changes and selection of all 96 private climb slots. It also verifies
that Enabled mode logs permission, native climb entry and private sprite selection.

The 2026-10-02 continuity regression also runs a complete five-rung ascent (480
native updates), exit and connection unregistration. It verifies that the initial
sprite group/mode are restored, rather than settings overwritten by our own hook
on later ticks. Delayed Unity requests for standing or the preceding climb phase
must resolve to the coherent live native climb phase, including 12-to-1 ascent
and reverse descent boundaries in all eight facings. State/identity/death guards
still exclude native Pikeman death art. Restore the fixture's ground tile after
the full climb before testing the independent wall-approach helper.

Source from commit `b74471a`, saved as
`../backups/ladder-loop-research/HopliteLadderRoute-before.cs`, fails the new
delayed-standing regression. The current source passes. Before/after output is
retained with the DLL-only installation backup in `hoplite_ladder_continuity_fix.json`.

To demonstrate the regression, supply the old source with
`-p:RouteSource=../backups/ladder-research/HopliteLadderRoute-before.cs`.
The original pre-fix source fails the first permission assertion despite its
"route Enabled" startup log. The permission-only correction from commit `2395199`
passes permission but fails the new tick/path-mode assertion. The current source
passes both. Save either historical source under the ignored backups directory
and use `RouteSource` to reproduce its failure.

This fixture does not assert the complete live cursor/order dispatch, wall ownership
rules, a full map's micro pathfinding, live wall-top exit, ladder destruction or visual
alignment. Its synthetic graph establishes the missing macro filter and the native
permission/connection/climb/renderer boundaries without another game launch.

The approved R3 art integration also asserts the native `GameUnit+0x58`
horizontal offset after each 96-update rung in both directions and all eight
facings. The native offset steps are `[2,3,2,0,-2,-3,-2,0]`; descent reverses
their signs. The managed map bridge projects each offset unit to two screen
pixels and the 15-unit height step to 30 screen pixels. The R3 packed pivots
spread these movements across the reviewed cycle, matching the native boundary
without flattening the ascent or altering local limb poses.
