# Border Rider R138 in-game art route
**Current delivery audit (2026-12-08):** [R170](../../art/border_rider/production/r170/README.md). The old addon is retired; new save/lifecycle/cache corrections are source-verified only. All29 approved sources survive unchanged, but full29-action/6-coat/7-shield assets and current DDS integration are not complete. No installed candidate or new game-test request.


**Current source: R164 / 0.1.2 candidate, not installed.** Independent playback,
seat-pivot and layer-isolation corrections are documented in
[correction_r164/README.md](correction_r164/README.md). The current live component
captured there is 0.1.1, with a stale Preview pin and recorded startup refusal.
The historical R138 description below is not a claim that the corrected bank
has been exported or installed. Full corrected export and author live QA remain
open; the regular packager/stager refuses incomplete or old art.

For a source-only committed check, run
`correction_r164/build_source_candidate.py --commit <commit> --game <game> --out <fresh-result>`.
This creates its nonreleasable atlas fixture from the committed pilot, verifies
its exact hashes, and performs no game write. The fixture has no release marker.

Version0.1.0 is an isolated BepInEx companion for the approved equipped action
scenes. It leaves the installed Preview, Units, balance, audio, other troops and
author configs intact. It draws only Preview's saved Border Rider identity, plus
its armed paired editor ghost. It adds no native detours or unit-memory writes.

The private Preview adapter is guarded by an exact installed DLL hash and member
contracts. `checks` checks the actual installed members by Cecil and deliberately
breaks them. A later Preview release requires a new contract check and a new
committed `preview.sha256`; a different binary is refused rather than guessed.

Native Horse Archer slots choose private actions. Native camera-relative horse
and target headings select64 combinations in each of the standing/moving banks;
source aim1 is front-right, so the native relative index runs in reverse.
Native gait and rider shot clocks are independent. The four-second moving-source
capture sampled five0.8s horse cycles: inverse lookup `(gait*13)%32` recovers all
32 gait poses. Read-only `seat_anchors.py` measures saved visible hip rings at
every exported phase. The upper sprite pivot shifts to that selected lower
phase's hip anchor; the original body, rig, textures, weapons and cloth are never
edited. This is translation in the sprite plane, not an additional3D solve.

Both layers use the game's rider palette with actual owner remapping and native
transparency. Horse coat is baked into RGB, while the existing3D-authored R mask
tints the blanket, harness, outfit and shield. G remains the native foot clip
channel. All pivots and mask pages retain the approved export. Sprite pages load
on demand; inactive tracks are evicted above768MiB. Active and editor-ghost
textures are retained even above that target. No texture compression alters the
approved pixels. The first use of a track may produce a short loading pause.

The standing source idles run at their10.67s clock, selected units use attentive
spear idle, and returning from riding/melee uses the approved2.53s spear lift.
Deselection from attentive idle also uses that lift; its end joins relaxed
phase0 before starting the relaxed clock (see `LIFT_JOIN_REVIEW.md`).
Native melee's two contact phases map to two complete0.9s lance thrusts with
intermediate frames; attack sounds/damage cadence stay with their existing
owners. The full action plays uniformly; native hurt-audio counters are not
treated as damage or a reason to truncate recovery. The existing developer Cheer
invokes the approved four-second cheer. Both falls interpolate within the native
75ms fall phases, end on their exact grounded source frame63 and keep native fade.
The driver also discovers already-painted exact Border Riders once per second,
so late sprite/shader readiness cannot leave a whole old rest loop on screen.

This initial art test is **Bay/Chi-Rho only**. The six horse coats and additional
shield-pattern atlas exports, disease-without-blood bank, and automatic hybrid
melee pursuit are tracked separately and remain open. The mounted-hybrid native
prototype is not installed by this package. Bow idle/selected/carry sources are
included for later hybrid presentation routing; only the active native states
and the developer Cheer are routed now. High/low lance actions use native target
elevation when available. This package does not claim all gameplay is complete.

Reproduction (from this repository's committed export, game closed for install):

```powershell
python runtime/border-rider-actions/prepare_art.py
dotnet build runtime/border-rider-actions/BorderRiderActions.csproj -c Release
dotnet run --project runtime/border-rider-actions/checks/Checks.csproj -- "<game>" test runtime/border-rider-actions/assets
dotnet run --project runtime/border-rider-actions/checks/Checks.csproj -- lifecycle runtime/border-rider-actions/_work/lifecycle
```

The production-source lifecycle harness exercises Begin, delayed readiness,
private identity bridge, managed paint forwarding, driver, final sprite/material
assignment, owner changes, selected/rest/lift/cheer/melee/death, load/reset,
recycled IDs, incompatible carrier, changed dependency hash, missing texture,
another mod's result, late-painted renderers, paired ghosts and active-cache
protection. **Boundaries**:
Unity/texture/shader/scene loop, MonoMod dispatch and the native unit store are
test doubles. Actual installed metadata and the net481 build/whole-install ABI
are checked separately. These tests do not prove live initialization, appearance,
native navigation, combat balance or author acceptance. Logs distinguish
`art-route-ready` from bounded `first-action` observations.

Required author tests after the installed receipt: editor ghost and allfacings;
selected versus relaxed idle; ride then stop/spear lift; standing/moving bow at
front/side/rear targets; lance combat at different heights; both falls/corpse;
owner/team colour on rider and saddle; ordinary Horse Archer beside it; save/load.
The agent never launches the game or takes desktop input.

Self-audit only, not independent review. Deployment uses the repository lock,
fresh dependency check, committed build, rollback and protected-file hash gate,
then the whole-install AbiCheck. Any new native/memory-write concern remains
outside this art-only release and must receive its separate review.
