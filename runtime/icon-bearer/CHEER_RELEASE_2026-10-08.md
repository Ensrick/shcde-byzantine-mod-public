# Approved Icon Bearer cheer R11 — controller0.1.5

Author approval on October8: “Fine good enough, get it installed.” This approves
the R11 four-view preview/close-banner clip and authorizes export/installation.
It does not accept the later in-game playback. The current installation is in
`installed.json`; source/action/delivery authority is
`../../art/icon_bearer/review/victory_r8/CURRENT.json`. I-11/U-ICO-11 remain QA.

## Frozen art and exact playback

Scene `icon_bearer_victory_r11_LOCAL.blend`, SHA-256
`f0713e4e77c94c485644f65ebf6ce98bcd6c45297eaaaa86796813246970c067`;
action `IbVictoryR11_Sword_Raises_Banner_Wave`. Use the preserved local scene
beside its verified native cache, through `art/icon_bearer/final_scenes` junction.
Do not rerun the old proposed-review recorder after approval.

Private `IconBearerVictory` bank: every integer scene frame85..220 inclusive,
136 phases x eight facings, at30fps (4.533s). Body motion ends at175; recovery
retains the live cached cape/banner motion to220. No speed compression, frozen
tail, new voice line or shared/native healer animation slot. All1088 frames
have body/team coverage, nonempty partial-alpha shadow edges and fixed64PPU,
with source R96 team scale.374/full mask. All crops round-trip and fit the canvas.
Original approved small sewn right-shoulder cape/sleeve overlap remains disclosed.
Packed contact sheet inspected at start, both raises and both recovery endpoints
in all eight facings; neutral pixels are multiplied by native player colors.

## Runtime routing and preservation

Companion reads the installed `UnitSprites.cheerActive/cheerStarted` clock.
Only a tagged living Icon Bearer with matching global identity and an idle native
snapshot receives the private bank. Moving/fighting units keep their existing
presentation. Deaths, stock healers, multiplayer and replaced owner/identities
do not receive private Cheer. Missing/corrupt optional victory art logs
`victory-inactive` and leaves the accepted combat route active.

Native audition ends after3.5s; the private bank keeps its complete recovery to
4.533s. Early explicit Stop cancels it. The next click restarts it; normal idle
returns afterwards. No AI state7, victory timer, healing action, save payload,
aura, attack phase/speed or unit size changes. Thirty-eight protected compiled
native/controller/guard/pace/scale methods are identical to installed0.1.4.
No new native hook is introduced. Existing exclusive-hook conflict refusal,
native fighter tests and identity/startup gates remain required.

The installed native menu contains the reflective shared Cheer bridge, but its
`ByzantinePreview.cfg` setting `Editor/BroadCheer` was false. The installer enables
that single setting, with a retained backup. This makes the native-menu button
start the same existing broad audition as the small developer button. The Preview
DLL and its art are preserved. Other units keep their existing authored cheers.

## Required dependency review and build hardening

Fresh official authority confirmed Script Extender2.14.0. Its complete official
archive and all executable installed members matched the registry SHA-256.
BepInEx5 LTS bootstrap was5.4.23.4; complete official5.4.23.5 was applied with
backup, published archive digest verification and unchanged plugins/patchers/
configuration. Doorstop launcher configuration is preserved. The combined gate
checks276 exact executable package members; currency/authenticity is separate
from feature activation. Its receipt is included in the install record.

The build audit found SDK candidate discovery selected an old BepInEx DLL from
the newly retained rollback folder before the declared HintPath. The dependency
checker rejected that actual compiled assembly. The project now searches declared
HintPaths and framework directories, excluding recursive candidate DLL discovery.
Same workspace dependency check is GREEN afterwards. Installation builds in a
fresh committed Git export and checks the active installed stack both before
building and immediately before replacing files; changed inputs invalidate it.

## Executable evidence and reproduction

Use headless Blender4.4 with the standard hidden runner, complete approved scene
and caches; **pass an absolute output directory**. An initial relative export
wrote the first image at the drive root and failed its path assertion. The failed
log is retained locally; the successful full export uses the absolute workspace
path. No model/cache was rewritten. Typical reproduction:

```powershell
$out = Join-Path (Get-Location) 'runtime/preview/out/icon_bearer_victory'
& art/varangian/gear/run_blender.ps1 -Script runtime/preview/tools/render_identity_sprites.py -Tag ib_victory_export -TimeoutSec 7200 -ScriptArgs '--unit','icon_bearer_victory','--out',$out,'--blocks','victory'
& runtime/icon-bearer/build_victory.ps1
& runtime/icon-bearer/checks/reproduce_victory.ps1 -GamePath $gameDir -AtlasPath runtime/preview/out/identity_units/IconBearerAttacks/body_bedouin_healer -VictoryPath runtime/preview/out/identity_units/IconBearerVictory/body_bedouin_healer
& runtime/icon-bearer/install.ps1
```

The actual committed0.1.4 entry/adapter/loader/Paint remains idle after developer
Cheer (expected RED). Same fixture/candidate is GREEN with2190 assertions: every
phase/facing, actual team-mask assignment, complete cloth recovery beyond native
timeout, repeat/cancel, move/combat/stock/recycled/death/MP/chop/owner isolation
and optional-art failure. It also runs in the game's installed embedded Mono
in an isolated console process. Unity hosting/native controller are doubles
in that managed fixture; it does not render GPU pixels or prove live acceptance.
Existing82 managed startup assertions, actual native FSM/orders and earlier
startup/serialization/presentation/chaining regressions remain installer gates.
Native tests load the game DLL into a console, with declared engine/audio/timer
boundaries; they do not start Unity/Steam or prove a complete live SE session.

## Author game test and read-only diagnostics

On the next normal launch, place idle Icon Bearers facing several directions
and press the native-menu **Cheer** button. Both hands should raise together
twice, with banner/cape recovery, then return to idle. Repeat the click. Moving
and fighting units should retain their actions; a stock healer should stay native.
Review color/scale and cloth joins at real game size. No game was launched or
controlled during this installation.

Required capability evidence after the author's launch: logged controller0.1.5,
`victory-art-ready`, a `stage=paint ... bank=victory` sample on an exact Icon Bearer,
then a matching final-camera observation and a subsequent idle paint. An installed
hash or general `controller-ready` alone does not establish working Cheer.
Diagnostics remain bounded (32units/3000records); bank transitions now force an
observation so a short cheer cannot disappear between periodic samples.

Rollback remains `runtime/icon-bearer/rollback.ps1` for the owned companion/art.
Bootstrap and native-menu config backups are separate; installation receipts
identify them. Proper melee audio stays OPEN I-09 and is unchanged here.

## Post-install compatibility and shared-owner coordination

All twelve installed companion/art hashes match the committed-source receipt.
The current exact binding/native-site audit is recorded separately in
`CHEER_INSTALL_VERIFICATION_2026-10-08.json`; it must pass before handing the
installation back as ready for the author's test. A private-controller PASS
does not make a broken shared troop plugin usable.

The first whole-install audit found the already-installed ByzantineUnits0.1.56
still bound to three obsolete SE2.12 fields. This is the existing October8 ABI
incident, not a new cheer hook. The Sentinel chat owns its0.1.57 installation;
that exact staged candidate passes AbiCheck against SE2.14. Do not replace the
shared owner with the migration fallback in parallel: its pending installation
pins the original owner hash. Leave the approved cheer/art installed, preserve
its receipt and rerun the whole-install audit after the owner migration.

Coordination notice: the cheer delivery also maintained the complete official
BepInEx5.4.23.5 bundle. Any pending owner plan that pins older bootstrap bytes
must refresh its dependency review and committed build rather than relaxing the
hash gate. No owner art, source, DLL or installation receipt was changed here.

Resolved at08:44 Chicago: the Sentinel chat installed ByzantineUnits0.1.57
from `d270e0d7ae0574f721da9e444e07f0ef2e12d0b8` against the maintained stack.
The cheer chat then reran its exact whole-install gate: **PASS,23 assemblies,
zero broken references**,370 SE patterns located and53 native sites checked.
Five existing shared-site warnings remain recorded; this offline audit does
not establish live hook coexistence or author acceptance. The private cheer
controller has zero errors/warnings, and all twelve installed cheer/art hashes
still match. Fresh official dependency review also passes all276 members.
`CHEER_INSTALL_VERIFICATION_2026-10-08.json` pins both the unchanged cheer DLL
and the corrected shared owner. The earlier blocker above is historical.
