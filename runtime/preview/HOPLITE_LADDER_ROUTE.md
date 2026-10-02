# Hoplite ladder-climb route

The second failed session (23:14–23:16 on 2026-10-01) logged permission granted
but no climb entry. The missing gate was `GameUnit.r_PathConnectionMode` at
unit offset `0x35C`: native Pikeman initialization assigns 0, excluding ladder
connections from macro routes. The cursor already queried mode 1 after the
permission fix, while the unit planner still queried mode 0. A wall with an
available ladder therefore offered movement that the planner could not execute.

The route now sets mode 1 only on live, exact-tagged Hoplites, reconciles it on
ticks after creation/load/native resets, and restores changed modes on disposal
when the same identity remains present. Global type tables and path profiles
remain native. An explicit nonzero mode is preserved. Enabled diagnostics include
the path mode as well as permission, native climb and private sprite milestones.

The expanded [native fixture](ladder-checks/README.md) uses real inline hooks in
an isolated process. The previous permission-only code fails its path-mode check.
The correction passes native macro query, connection selection/registration and
entry to state 104 without forcing that state, plus the 96-slot ascent/descent
checks. Native wall selection and ground approach helpers also pass with no usable
ladder. The complete live cursor, wall-top exit and visual alignment remain unverified.
See [routing correction receipt](hoplite_ladder_routing_fix.json) for the installation.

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
- The native initializers at RVAs `0x19A240` and `0x19C130` copy the per-type
  path mode from `0x32B0C0` into unit `+0x35C`. Pikeman/Swordsman use 0;
  Archer/Spearman/Maceman use 1. The planner at `0x196280` passes this mode to
  macro query `0xE2610` before selector `0xDF720` checks permission. Mode 0
  excludes class-1 records; mode 1 includes all; mode 2 includes only ladders.
- The wall cursor at `0x8C5F0` uses selection predicate `0x182750` and a mode-1
  macro query for permitted climbers. A successful query selects movement; a
  failed query falls through to its enemy-wall attack/approach branch. Its
  approach helper `0xB72C0` uses selected units' path mode through `0x18DC40`.
  No cursor, alliance, wall-damage or surface-bypass function is patched.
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
   lookup for every other query. Also reconcile the exact Hoplite's per-unit macro
   mode from 0 to 1 so the native planner can reach connection selection.
   Do **not** alter the global permission table or temporarily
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
   Select phase/facing from the coherent live native image under the engine lock;
   Unity's requested slot can lag behind at entry or rung boundaries. The state guard is essential because the same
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
DLL hash as fail-closed cases. The isolated native fixture covers routing entry, one-rung
ascent/descent, identity guards, Trace and disposal; the remaining live scenarios and
the author's in-game visual review are still pending.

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
before staging. The isolated fixture proves native route selection on its synthetic
graph; it does not prove live map/cursor behavior or visual alignment. The following
is the original live candidate procedure: use `LadderMode=Trace` during a user-launched game
to compare a tagged Hoplite, stock Pikeman and a native climber. Then test
`Enabled` only in a reversible local build with one unit, including ascent,
descent, wall-top exit, ladder destruction/state 112, interruption, save/load,
all eight facings and config-off rollback. A live crash or routing mismatch
means return to `Off` and remove the candidate package.

The source facts above come from `art/hoplite/CARRIER_PIKEMAN.md`,
`art/hoplite/CARRIER_ARCHER.md`, `art/hoplite/CARRIER_SKIRMISHER.md`, the installed DLL named
above, `runtime/preview/src/HoplitePlacement.cs`, `runtime/preview/src/SpriteSwap.cs`, and the
Script Extender 2.8.0 source in the sibling `ranger-sprite-prototype/vendor/runtime-research`.

## Live climbing / cycle continuity correction — 2026-10-02

The author confirms the Hoplite climbs in game. The preceding live log contains
the native state-104, connection and private-sprite milestones. Current complaint:
he climbs in place within each cycle, is too vertical for the leaning ladder, and
briefly flickers between standing and climbing at cycle boundaries.

Local audit of the fingerprinted DLL's `FUN_18019AB10` establishes one 12-pose
sequence, eight updates per pose. Its phase tables at RVAs `0x32CB88`/`0x32CBA0`
are 1–12 for ascent and 12–1 for descent. Height changes by 15 only at the
96-update rung boundary. The common unit loop calls this shared routine for a
ladder connection; it does not require two alternating climb actions.

The installed art's `art/hoplite/game_ready_r1/render.py`, `Ladder.__call__`,
subtracts the pelvis rise from every pose under the mistaken assumption that
native height supplies continuous ascent. This leaves the body stationary until
the native rung step. A separate Round 3 review retains the original 0.30 m
within-cycle motion and applies a rigid 30-degree lean from vertical to the
equipped figure and preview guide. Camera stays fixed for two consecutive rungs.
The guide is review-only; no ladder is exported for the game. Native projection
and pixel-height matching still need alignment work before the revised sprites
can be claimed game-ready. The installed production export remains untouched.

Two runtime corrections are installed independently: delayed Unity image requests
use the current native phase while exact live identity/state guards hold; the
shared update remembers presentation settings before its first call and restores
those on native exit. Previously, the equality guard could expose carrier art,
and repeatedly saving group 889 meant exit restored our own climbing settings.
The previous installed source fails the new delayed-standing regression. The
current source passes all 96 slots, ascent/descent in eight facings, delayed
requests at seams and a real five-rung native exit with connection unregistration
and presentation restoration. Release build has zero warnings/errors; PreviewChecks
and native binary checks pass. Whole-DLL decompilation compares identically
outside `HopliteLadderRoute` and assembly informational version.

Receipt: `hoplite_ladder_continuity_fix.json`. Revised 3D art is pending author
review at `art/hoplite/review/ladder_lean_r3_2026-10-02/`; it is not installed.
No game was launched during this correction. Post-fix live flicker, projection,
ladder destruction and interruptions are not yet verified.

## Approved R3 art installed — 2026-10-02

Author approved the angled review and requested installation. The isolated
`art/hoplite/game_ready_ladder_r3` export is now installed across fourteen
appearances and the default copy. The native projection audit found that
`GameUnit+0x58` is the horizontal offset, not vertical height. The managed map
bridge maps the 15-unit rung height to 30 screen pixels and the offset to twice
its value in pixels. Packed pivots spread this translation through each cycle
at the existing 0.9 scale while preserving the reviewed pixels and local poses.

The native fixture now asserts horizontal rung steps in ascent/descent for all
eight facings. Native checks, the complete decoded package and PreviewChecks
pass. The install preserves the current DLL and its previous continuity fix;
no new runtime binary was needed. LadderMode remains Enabled. Installation
receipt: `art/hoplite/game_ready_ladder_r3/installation.json`. Exact live ladder
alignment and playback are still unverified; the game was not launched.

## Horizontal centering correction installed — 2026-10-02

The author confirms the R3 climb is much better, with a remaining constant side
offset about a ladder's width. Read-only measurement attributes a 21.672-pixel
diagonal / 30.649-pixel side-view displacement to the R3 tilt about its ground
anchor. `art/hoplite/ladder_alignment_r4` restores the original first-pose pelvis
horizontal anchor with constant per-facing pivot changes. All vertical placement,
native offsets, phase/rung movement, pixels and runtime code are preserved.
Full package and runtime checks passed; all fourteen appearances plus default
are installed. Receipt: `art/hoplite/ladder_alignment_r4/installation.json`.
Exact live centering still awaits the author's game test.

## Shadow-free climbing installed — 2026-10-02

Author confirms the ladder animation is good and requests no climbing shadow.
`art/hoplite/ladder_no_shadow_r5` omits the separately composited ground-shadow
layer using the original Cycles body RGBA. All frame tables and pivots remain
byte-identical, retaining the approved tilt, R4 alignment and native cycle/rung
movement. Opaque body pixels and source team regions are preserved. Full decoded
package and runtime checks pass. Fourteen appearances plus default are installed,
with runtime/audio/configuration unchanged. No game launch was performed.
Receipt: `art/hoplite/ladder_no_shadow_r5/installation.json`.
