# Hoplite ladder regression and native fixture

Run `dotnet run --project runtime/preview/ladder-checks/LadderChecks.csproj -c Release`.
This Windows test runs the production `HopliteLadderRoute` callbacks against
the installed, fingerprinted `CrusaderDE.dll` permission and shared climb routines.
It allocates a separate unit manager and sets up one native ladder record in this
test process. It never launches the game, attaches to a game process, writes the
game DLL, or changes the installed mod/config.

BepInEx hosting, detour installation and saved identity storage are test doubles.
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
and real native ascent/descent of one rung in all eight facings. It verifies
height changes and selection of all 96 private climb slots. It also verifies
that Enabled mode logs permission, native climb entry and private sprite selection.

To demonstrate the regression, supply the old source with
`-p:RouteSource=../backups/ladder-research/HopliteLadderRoute-before.cs`.
The pre-fix source fails the very first permission assertion despite its
"route Enabled" startup log. The corrected source passes.

This fixture does not assert live order dispatch, full macro pathfinding, actual
inline detour execution, wall-top exit, ladder destruction or visual alignment.
The user's failed session already confirmed that the inline hooks installed.
The fixture establishes the specific identity rejection and the corrected
permission/climb/renderer boundary without requiring another game launch.
