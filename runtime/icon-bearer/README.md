# Icon Bearer movement and attacks

The author's 2026-10-07 correction is the contract: Crossbowman speed and walking
by default; reserve the sprint for an editor setting a faster speed; remove
inherited Healer behavior so he can attack. The author's live review of 0.1.0
FAILED: the requested changes had no effect. The preserved session loaded the
plugin but contains no controller-ready message. A reproduced startup defect
can prevent activation. See
[the formal incident audit](INCIDENT_2026-10-07.md) and
[mandatory engineering gates](../../ENGINEERING_REVIEW.md).
0.1.1 also FAILED in game: diagnostics reach owner-ready, then the production
attack loader throws for `System.Runtime.Serialization`, absent from the
installed game. The 0.1.2 correction removes that dependency. Its entire art
loader and startup now run in the game's embedded Mono in an isolated offline
fixture; the current [receipt](installed.json) controls deployment state.
That test does not establish in-game acceptance.

Author's next live verdict on 0.1.2: "Better"; he now requests a 15% smaller
unit and 35% faster attack animations, and reports missing proper melee sounds.
Version 0.1.3 implements only that presentation tuning. I-07/I-08 track the new
size/timing review; I-09 keeps melee audio open. See
[the tuning review](TUNING_2026-10-07.md). Earlier activation failures remain in
the historical incident; the latest verdict is partial progress, not a claim
that every unit requirement passed.

Next live verdict on 0.1.3: attack speed is good; size is too small, enemy
attack orders still fail, and attacks have standing gaps. Version 0.1.4 changes
world scale to 95% of original, fixes the exact native Healer-only selection
gate and chains active attack cycles without their settled-pose tail. The
approved 1.35x strike playback rate is retained. See
[the formal chaining/order review](CHAINING_REVIEW_2026-10-07.md). I-05/I-10
remain open pending corrected live review; I-07 needs the new size verdict.
I-08 records the author's speed approval, and I-09 melee audio stays open.

Victory is explicitly missing: the native Healer never celebrates and the
current approved Icon Bearer checklist has no victory clip. The developer
audition consequently skips him. I-11/U-ICO-11 track a dedicated authored clip
and exact-unit playback; see [the missing-action record](VICTORY_TODO.md).

This separate add-on preserves the installed `ByzantineUnits` DLL, saves, voices,
armor/support aura and existing art. It reads exact identities from that owner's
`UnitPlacement.TryReadTag` and reads its loaded sprites. Only the key
`byzantine:icon_bearer`, a matching live global ID and carrier 79 qualify. A
recycled slot, stock Healer, dead unit, incomplete art, incompatible DLL or
multiplayer session retains native behavior. No table of shared carrier stats
or graphics is rewritten.

## Native route

Pinned CrusaderDE.dll SHA-256:
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
The load-time code hashes and every used named unit-field offset are checked.
An existing inline detour at the Healer entry makes this add-on refuse to attach.

- Healer-only selection query `1969B0` runs native first. When it returns 1,
  exempt only a selected, living, controllable local exact Icon Bearer. Native
  enemy-cursor routine `08C5F0` can then construct an AttackUnit right-click order.
  Carrier IDs and selection counters are unchanged; stock-only Healers keep
  their original eligibility. Pinned query hash, conflicting-hook refusal and
  detach restoration are required.

- Healer update `174100` dispatches to Swordsman update `1483F0` for qualifying
  units. Native engine active-unit global is `9302C4`; no carrier-ID spoofing.
- Spawn initializer `19A240` copies shared table `32B960` to unit offset `2CC`.
  Stock Healer value is 0; Swordsman is 1. Common targeting `195170` requires
  that flag. Set it to 1 only on the exact unit, remembering its original value
  for detach, identity loss and native death. The first update enables targeting
  for the next common engine pass.
- Healing state 7 and carrier alert state 2 return to fighter idle, without a
  patient scan or direct healing. Native fighter states 106/107 handle troop
  and building attacks. Native death states 108–116 keep the Healer handler,
  which selects the already-approved Icon Bearer death banks correctly.
- Existing roster balance supplies the exact Icon Bearer's sword damage and
  defenses. This add-on does not rebalance those values. Native common melee
  damage still runs independently of the visual attack sequence.
- Speed tiers run from 0 (fast) to 6 (slow). Carrier's stock tier is 1;
  Crossbowman's stock tier is 2. Native-baseline resets become Crossbowman pace,
  and the roster's existing one-tier carrier speed offset is preserved. Faster
  type-editor changes to the carrier remain relative to that baseline. Other
  per-unit speed overrides are retained when they differ from the native base.
  Selecting sprint uses effective tier < live Crossbowman tier. A per-unit
  edit equal to the carrier baseline cannot be distinguished from a native
  reset; use the type editor or an override of the final movement tier.

## Approved art and reproducible export

The accepted scenes, meshes, materials, grips and cloth caches are read-only.
The new `unit_icon_bearer_attacks.py` inherits the final-scene renderer. It
samples R94 source frames 85–157 and R85W frames 61–205 at 64 phases, with
eight frozen-mesh facings each. It preserves the R96 material albedo and full
strength team mask; no painted sprite recoloring or new AI art.

Private atlas `IconBearerAttacks/body_bedouin_healer`: thrust slots 0–511,
cut slots 512-1023. In 0.1.3, playback is 1.35x the 0.1.2 rate: cut 195 to 144
native beats, thrust 98 to 73 (40 Hz; rounding within one beat). Fractional
intervals are distributed over the audited 15-entry cut and 14-entry thrust
sequences. Both troop and building action clocks include recovery; native
variant change/counter wrap resets the visual clock. In 0.1.4, complete active
windup/contact/recovery phases 0–47 (cut) and 0–55 (thrust) play at that same
rate. Their 108/64-beat cycles exclude the baked settled-pose tail. While a
valid enemy remains, recovery must chain directly into the next attack without
an added standing-idle gap; cancellation/target loss still follows native logic.
This visual timing change does not increase separately processed contact damage.

Exact-tagged world renderers use cached clones of the selected sprite at
95% width and height, including native deaths and fallback poses. This is 5%
smaller than original 0.1.2, superseding the 15% reduction. Clones change
only pixels-per-world-unit; the texture bytes, atlas rectangle, foot pivot,
materials, team masks, native renderer transforms and position remain intact.
Original owner sprites and attack atlas pixels stay read-only; this is neither
a rerender nor sprite recoloring. Recruitment/editor buttons are unchanged.

Use headless Blender with the repository runner, setting
`ICON_BEARER_ATTACK=thrust` or `cut`, one process per bank:

```powershell
& art/varangian/gear/run_blender.ps1 -Script runtime/preview/tools/render_identity_sprites.py `
  -Tag icon_bearer_attack_thrust -TimeoutSec 2400 -ScriptArgs `
  '--unit','icon_bearer_attacks','--out',"$PWD/runtime/preview/out/icon_bearer_attacks",`
  '--blocks','thrust','--samples','8','--resume'
& runtime/icon-bearer/build_attacks.ps1
```

The approved source junction and corresponding `blendcache_*` folders must
exist as described in `art/icon_bearer/CODEX_HANDOFF_2026-10-07.md`. Never move a
scene without its caches. Source and gear provenance remain in the generated
`sources.json`; the third-party sword retains its recorded license.

## Install and test

Commit the add-on inputs, then run `install.ps1 -GamePath <Steam game folder>`.
It builds and runs startup/identity/real-art-loader/renderer, package dependency,
installed-Mono, exact baseline regression, session-audit and native checks
from `git archive`, verifies 1024 private
frames and all file hashes, checks the installed owner ABI, and refuses a
running game. Only its own plugin folder is installed; the receipt records all
files, source commit, provenance hashes and backup. `rollback.ps1` moves this
folder aside and restores a previous version if one existed. No game launch.

The isolated console harness loads the actual native DLL in a separate process.
It uses test doubles for Unity/API/identity hosting and stubs map queries,
facing/bookkeeping and final damage during the acquisition fixture. Native
target acquisition, attack-state entry, both fighter sequences, Healer
trampoline, fingerprints and inline detour removal execute real code. The new
enemy cursor/right-click fixture executes real native eligibility and command
construction; map path reachability, drawing, speech and chore execution are
controlled boundaries. Sustained combat runs the real FSM/end routine over 700
beats with the shared timer arithmetic simulated. It does not assert live mouse
input, complete order execution, damage balance, audio or Unity rendering.

The separate startup harness links the real `Plugin`, `IdentityAdapter`, rules,
diagnostics, `AttackArt` and portable manifest parser. It exercises `Awake`, a persistent driver's callbacks, late
library replay, destroyed Unity owner shells, waiting/failure recovery, exact
bindings and actual sprite/material assignments. It parses the unchanged
private atlas, verifies its bytes and creates all 1024 frame entries and team
materials. Unity texture/sprite hosting and the native hook are doubles; PNG
pixel validation and native behavior have separate real checks. The net481
fixture executes these same managed sources with the installed game's embedded
Mono and active managed assemblies, in a separate process. It does not execute
the actual Unity renderer, game process or player commands.

`checks/reproduce_serialization_failure.ps1` exports the failed 0.1.1 loader,
requires its exact missing-assembly error/exit17 under installed Mono, then
requires the corrected actual loader to load the same atlas there.
`checks/check_game_dependencies.ps1` checks every direct reference of the
compiled controller against active installed files with exact assembly
identity, without SDK/GAC or archived-plugin fallback. Both gate installation.
`checks/reproduce_chaining.ps1` requires committed 0.1.3's native attack-order
rejection and settled-tail regression to fail first, then requires the candidate
to pass the same checks and actual native right-click command construction.
The embedded-runtime runner never opens a game/Blender window or attaches to
the user's game process.

## Diagnostics after a failed live result

`[IBDIAG]` records appear in `BepInEx/LogOutput.log` and in this add-on's own
`diagnostics/session-*.log`. Stages distinguish awake, library subscription and
capture, persistent driver/update, exact owner readiness, attack-art readiness
and native controller readiness. Prerequisite waits give explicit reasons and
remain recoverable. After 1800 driver updates without readiness, a stalled
startup record is emitted. Exceptions are terminal and identify the stage.

Movement samples report exact unit/global IDs, state, effective speed tier,
live carrier/Crossbowman tiers, facing, source/selected slots and selected bank.
Attack samples also include variant, native animation counter, target, delay
and cycle-start beat. At most 16 exact-selection eligibility records show when
the native Healer-only attack-order rejection is exempted.
Tier 2 versus Crossbowman tier 2 must select `walk`; a smaller tier selects
`run`. They also sample idle and attack routing. A camera pre-cull observer
compares sprite/material references after assignment; `finalMatches=false`
indicates a later overwrite. It is an observation at that callback, not proof
of final pixels. If a render pipeline does not invoke this callback, camera
coverage remains unknown. It never changes a sprite or sends game input.

Detailed tracing defaults on for this diagnostic release. Set
`[Diagnostics] TraceMovement = false` and restart to keep startup diagnostics
without movement/camera samples. There are at most 3000 records and 32 tracked
global IDs; caps announce themselves. Samples occur on state/speed/facing
changes or after 40 native beats. This bounded synchronous logging has an I/O
cost; it is a temporary diagnostic aid, not a permanent hot-loop profiler.

The read-only audit tool checks receipt hashes, config and session version;
preserves local raw evidence and refuses to infer acceptance:

```powershell
py -3.13 -B runtime/icon-bearer/checks/audit_session.py --game <Steam game folder>
```

Its JSON distinguishes loaded-without-readiness, wrong movement route, later
overwrite, ready-without-movement and no current-version session. An ordinary
restart without an Icon Bearer movement sample is insufficient evidence.
Nonzero exit means incomplete or failed evidence, not permission to launch the
game automatically. The author supplies the live result; the agent reads logs.

Author's live checks:

1. Place/recruit an Icon Bearer next to a Crossbowman. Move both over level
   ground: comparable pace, Icon Bearer walks; check several directions.
2. Select an Icon Bearer and right-click an enemy troop, then test a building.
   Verify attack cursor, actual order, thrust/cut, facing, recovery and damage.
   Keep a surviving enemy engaged: attacks must chain continuously without an
   added standing pause. Stop/target loss still ends combat normally. He should
   no longer approach friends to perform healing.
3. Optional: set a faster speed through the editor and check the sprint; return
   to Crossbowman tier and check walking. Stock Bedouin Healer must still heal.
4. Check idle/deaths, aura and save/load remain as before. Report acceptance
   against I-05 and I-06; do not infer it from compilation or the offline tests.
5. Compare the corrected 95% size. Approved active strike speed should remain;
   I-07/I-10 await this corrected review. Missing melee sounds remain I-09.
