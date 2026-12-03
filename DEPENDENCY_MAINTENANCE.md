# Maintained dependencies are a release prerequisite

Author requirement, October8, 2026: “we MUST make sure we always have SE
up-to-date as part of our process from now on” and “Dependencies have to be
maintained.” This applies across this project's runtime components.

Check dependency currency before changing an API/native-hook integration, before
a committed build, and immediately before deployment. Record exact installed
versions/hashes, official release authority and check time. Unknown or outdated
status blocks promotion; do not silently use a cached page or a local checkout
HEAD as proof of the latest release.

An outdated dependency is **reported** (to the author and as a work item with one
owning session); it is never a reason for whichever session notices first to swap
it on its own. The update itself goes through the compatibility gate below, with
its dependent rebuilds, the game install lock and the author's go for that version
(CONVENTIONS.md 4a). Until it is installed, plugin changes that need the new
version wait; unrelated work continues.

### Dependencies we extend, and their consumers (keep current)

| Dependency | Our extension | Consumers |
|---|---|---|
| Script Extender (official, unmodified since 2026-10-08) | ByzantineSdk (`runtime/sdk`): GameRecruitmentAPI, GameBarracksVariantAPI, GameMapperAPI, GameSimulationAPI, GameBuildingUIAPI; checks its SE contracts at startup and offline (`AbiTests sdk-contracts`) | StrongholdStaticPreview (Garrison), ByzantineNaval |
| Script Extender internals reached by reflection | the members listed in `runtime/sdk/src/Contracts.cs` | ByzantineSdk |
| A modified Script Extender build | none any more; the 2.12 fork's extension is preserved on shcde-script-extender branch `preserve/garrison-sdk-extension-2.12-fork` | none |

## Dependency inventory and update policy

| Dependency | Authority and maintenance |
| --- | --- |
| Script Extender | Fresh official GitLab stable releases API. Install the complete official package, verifying its published archive checksum and members. Compare installed assembly version and hash; match supported game build. |
| SE-bundled RedBird, R3, Noesis, Lua, native helpers and preloader | Maintain as the official SE bundle. Replacing one DLL from an unrelated newer package does not establish a compatible stack. Verify package signatures/manifests and preserve config. |
| BepInEx / game bootstrap | Check the game's supported distribution/channel and official release notes during dependency review. Maintain the current supported stack rather than mixing incompatible major versions. Record its version/hash separately. Before swapping the core, `py -3 tools/abi/check_candidate_bepinex.py --game <game> --candidate-core <staged BepInEx/core>` must pass (every plugin, the SE bundle and the patchers still link); then the author's go, the install lock and a journal entry (CONVENTIONS.md 4a). |
| Game/native library | Record game build and native binary hash; re-audit offsets/hooks when they change. Supported-game metadata is a gate, not evidence of working callbacks. |
| Shared mod APIs / companion plugins | Record actual deployed versions/hashes and owner release notes. Check declared required versions and readiness; preserve unrelated installations. Dependencies without a version authority remain explicitly unknown until inventoried. |
| Build/test tools and third-party packages | Use declared/pinned versions and lockfiles where available. Check official stable/security releases when maintaining the owning component; rebuild and test compatibility before changing the pin. |

Being current and being compatible are separate gates. Keep the maintained
dependency stack current, audit the actual shipped interfaces/hook ownership,
and prove the candidate activates on it. If the latest supported release breaks
our integration, fix/review the integration rather than concealing an outdated
dependency or claiming the update itself repaired gameplay.

## Compatibility gate (mandatory since the 2026-10-08 incident)

On 2026-10-08 the official SE 2.14.0 bundle was installed because it was current;
seven installed plugins no longer linked against it and the author's units went
stock in game ([incident record](docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md)).
From now on:

1. **Never install a dependency the installed plugins do not link against.**
   `update_script_extender.ps1` runs `tools/abi/check_candidate_se.py` after
   staging the official bundle and before touching the game: every installed
   plugin is resolved against the candidate SE (types, fields with their types,
   methods with their signatures), native sites are checked for new collisions
   with the candidate's hooks, and the ByzantineSdk contracts are checked. A
   failure stops the update with no game file changed.
2. **The update and the plugin fixes it needs are one transaction.** Migrate or
   rebuild every plugin the gate names (`tools/abi/AbiMigrate` for installed
   binaries, the owner's source build otherwise), stage them as a bundle and
   pass `-DependentBundle`; the gate checks them in place of the files they
   replace and the updater installs them with the SE (a failure restores the
   previous SE). Do not hand the game back between the two.
3. **Before telling the author to launch,** run
   `dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game <game> --native`
   and record the PASS line; any BROKEN plugin is a blocker, not a note.
4. **Our own APIs live in our assemblies** (runtime/sdk), never inside a
   modified Script Extender build: an official release silently deletes them.
5. **BepInEx is a binary dependency too.** Its core assemblies (BepInEx,
   Harmony, MonoMod, Mono.Cecil) are what every plugin and the SE itself are
   compiled against: `tools/abi/check_candidate_bepinex.py` before any core
   swap (it was swapped unchecked on 2026-10-08 at 07:48).

See [tools/abi/README.md](tools/abi/README.md) for every tool and command.

## Implemented Script Extender gate

```powershell
pwsh -NoProfile -File tools/dependencies/check_script_extender.ps1 -GamePath $gameDir -OutputPath $currencyReceipt
pwsh -NoProfile -File tools/dependencies/test_check_script_extender.ps1
pwsh -NoProfile -File tools/dependencies/test_update_script_extender.ps1 -PackagePath $officialZip -BaselineDll $capturedOldSE -FixtureRoot $freshIsolatedFixture
```

The checker reads installed PE metadata/hash without executing the assembly and
uses a fresh official paginated API query. Preview/upcoming/future releases are
excluded. Missing metadata, invalid hash, unknown release authority or a version
different from the latest published stable release blocks. Fifteen production
policy tests cover these conditions; fixtures do not establish network/package
authenticity or runtime coexistence.

The separate updater integration test exercises a simulated running-game
refusal, a complete official swap and an injected failure after replacement
that restores the prior bundle. It uses an explicitly stubbed process boundary
and fake game directories; official release/package queries remain real.

The scoped Fire Siphoner build records this dependency result in its plan. Its
installer checks currency again and requires the installed SE hash to equal the
build's hash. A dependency update invalidates older plans even if the troop DLL
baseline is unchanged. Other installers must adopt this same gate before their
next runtime deployment; their existing pipelines are not claimed retrofitted.

## Updating and verifying the stack

1. Preserve failed logs/installed inputs before updating. Download from the
   official release; verify the server-published package checksum and inspect
   the full package's paths, supported build and dependency changes.
2. Stage the bundle and run the compatibility gate against it, with every
   plugin rebuild or migration it requires staged as a dependent bundle (the
   updater does this before touching the game and stops on FAIL). Get the
   author's go for this version (CONVENTIONS.md 4a). Only then, while the game
   is closed and holding the game install lock, back up the owned package and
   config outside plugin scanning folders and apply the complete bundle
   together with the dependents (`-DependentBundle`). Never close/launch/control
   the game or update loaded modules to bypass this condition.
3. Keep user configuration and other plugins unchanged. Verify every installed
   package member and protected fingerprints. Preserve rollback and a separate
   dependency receipt; historical mod-build receipts stay immutable.
4. Re-run currency and `AbiCheck --game <game> --native` over the whole install,
   then identity/startup/coexistence tests. Discard staging plans built on the old
   inputs. (The ABI and native-coexistence part was already enforced before the
   swap by the gate in step 2.)
5. On the author's next launch, collect actual startup/capability evidence.
   Installation/current version alone does not establish working features.

`tools/dependencies/update_script_extender.ps1` implements the guarded official
bundle swap with rollback, unchanged existing config, package-member checks and
protected plugin fingerprints. Run with PowerShell7, exact verified package and
baseline hashes, fresh backup/output paths. It performs no game launch/input.
If the author starts the game during replacement, it stops further writes and
retains the backup for recovery once the game closes. It cannot lock out the
author's launch; never report runtime activation from this installation check.

## Recovering an interrupted official SE update

The maintained updater records its complete prestate before the first live
rename. Its write-through prestate and intent journal include the two owned
trees, root-file preimages or absence, candidate hashes, protected files, exact
request and writer identity. Temporary copies remain outside game scanning
paths. This supports recovery after process termination; it does not make the
multi-directory update atomic or qualify power-loss/filesystem recovery.

These commands are payloads for the existing bounded PowerShell 7 child. Keep
its original process/Job limits, live desktop reserve, deadline and log cap.
Supply `OwnerResultPath` as the fresh result path that the outer owner writes
only after its Job is empty and closed. Existing required update arguments and
the exact-version approval in [CONVENTIONS.md](CONVENTIONS.md#4a-the-shared-game-install-added-2026-10-08-incident)
still apply. Keep the fresh backup outside the game directory and on the
game's volume. Keep `OutputPath` outside both the game and backup directories.
An existing receipt file is protected and causes refusal before replacement.

```powershell
$seUpdateArgs = @{
    GamePath = $gameDir
    PackagePath = $officialZip
    ExpectedVersion = $expectedSeVersion
    ExpectedPackageSha256 = $officialZipSha256
    ExpectedBaselineSha256 = $installedSeSha256
    BackupPath = $freshSeBackup
    OutputPath = $freshSeReceipt
    OwnerResultPath = $freshSeOwnerResult
}
& ./tools/dependencies/update_script_extender.ps1 @seUpdateArgs
```

A terminated Job is a failed attempt. Preserve its actual result/logs, staging,
backup and install lock. Do not rerun the normal update into those paths or
launch the game during a mixed/unknown state. The PID stored by the short-lived
`install_lock.py acquire` command is not proof that the writer has stopped.
Require the original owner's actual empty/closed Job receipt and the updater's
PID plus creation-time identity to be gone, then obtain fresh resource admission
for a separate bounded repair using the same original arguments:

```powershell
$stoppedSeOwnerHash = (Get-FileHash -LiteralPath $freshSeOwnerResult -Algorithm SHA256).Hash
& ./tools/dependencies/update_script_extender.ps1 @seUpdateArgs -Recover `
    -StoppedOwnerReceipt $freshSeOwnerResult `
    -ExpectedStoppedOwnerReceiptSha256 $stoppedSeOwnerHash
```

`-Recover` requires that exact receipt path to match the durable `OwnerResultPath`,
its pinned hash to match, and `jobEmpty` and `jobClosedAndInvalidated` to be true.
The original writer identity must no longer be alive. The game must be closed
and the original transaction's lock token must still own the install. A missing
owner result or an update started without `OwnerResultPath` cannot use this
recovery entry. Never replace those prerequisites with a fabricated receipt or
break a foreign/stale lock on the strength of its acquisition PID.

Before restoring any live member, recovery checks protected files and every
owned/root/dependent preimage against known old, candidate or absent states.
Unknown bytes, changed backups, lost ownership or game activity refuse repair
without overwriting them. Recognized candidate success receipts are retained
under `revoked-receipts`; their former presence cannot establish installation
success. Recovery restores the complete old cohort, verifies its fingerprints,
runs the native ABI check, writes `recovery-result.json`, records the outcome in
the install journal and then releases the lock. An incomplete repair retains
the lock and rollback evidence. Keep the game unavailable until an independently
verified complete cohort is present.

The restartable hard-kill entry currently supports **updates without
`-DependentBundle`**. Normal coordinated dependent-bundle installation and
catchable-error rollback retain their existing route. A transaction involving
a dependent child's interrupted writes needs a separately qualified recovery
strategy; the new entry refuses such a snapshot. These limits also exclude
unknown foreign file changes and filesystem/power loss. Actual process-death
qualification used same-volume local fixture paths; other output-volume
publication and interrupted-recovery layouts remain unqualified. Successful
restoration is evidence for the old cohort, not installation of the new version.

The existing transaction fixture offers `-Phase OrdinaryA`, `OrdinaryB`, `Crash`
and `RecoveryDispatch` for separate fresh roots under the same bounded owner.
Both ordinary groups are required; atomic helper controls run in A. Default
`All` retains the complete suite. Its process-death cases kill actual owned
PowerShell children between real moves. The Job-closure payload, release API,
install lock/journal and native ABI boundaries are explicitly controlled in the
fixture. Fixture success does not establish those real integration boundaries,
version approval or an installed-candidate launch. After a complete real update,
verify the actual installed cohort and journal, then perform the required silent
startup check before author visual/feel testing.

## Coverage and remaining adoption

SE has an executable currency gate and scoped release integration. Maintenance
of the other inventory entries is mandatory procedure; automated official-release
checks and rollout into every companion installer remain open work. Do not
report those dependencies as current merely because SE is current. Record the
actual review state for each candidate's required stack.
### Coordinated rollback regression

The updater snapshots supported dependent targets before replacing the official
bundle. Late publication or child failure restores the complete old set before
whole-install ABI validation; unexpected foreign changes or lost ownership stop
recovery with an explicit error and retained backups.

`tools/dependencies/test_se_dependent_transaction.ps1` exercises actual updater
control flow against an exported baseline and candidate with genuine PE inputs.
`tools/abi/test_install_transaction_failures.py` exercises the corresponding child
installer failures. Both require fresh isolated fixture roots. Their external
API/process/native-ABI boundaries are controlled and are documented in their
results; focused PASS does not replace fresh official authority, real ABI/SDK or
the mandatory installed-candidate launch. See [DEP-TXN-01](docs/issues/dependency-transaction-20261020/REPORT.md).

## APIShared package transactions

`tools/dependencies/update_apishared.py` keeps the existing install and rollback
commands. Official package authenticity, all-consumer candidate ABI qualification,
the version go and silent launch verification remain separate prerequisites.
The package adapter delegates file replacement, rollback and receipt publication
to the maintained `install_abi_migration.install` transaction. Config and unlisted
user files stay protected. An incomplete rollback retains installation ownership;
it does not make the mixed cohort available for another update.

The currently qualified route supports an existing complete package with an
unchanged owned file domain (the 0.73.4-to-0.74.0 package has 82 members). Initial
installs, added/removed members, changed owned files and unverifiable originals
refuse before mutation. Do not work around a refusal by deleting a manifest or a
user file. Extend and qualify the transaction for the required domain instead.

New `apishared_install/1` receipts include the shared transaction's exact original
hashes and support the existing rollback command without extra arguments. Legacy
receipts did not record original publisher/tool hashes. Previously the updater
trusted those backup bytes; it now refuses an unverified legacy rollback before
mutation. Supply the original official release's complete provenance with its
separately published digest (not a hash generated from the backup):

```powershell
py -3 tools/dependencies/update_apishared.py rollback --game <game> --receipt <old-install-receipt> --provenance <old-official-provenance.json> --provenance-sha256 <published-provenance-sha256>
```

The proof must cover the exact restored domain, match the legacy receipt's plugin
preimages, and match every backup member; the proposed payload's manifests and
bootstrap pair must also agree. A backup cannot certify itself. This deliberate
refusal protects existing saves and user work; the CLI's existing required
arguments and new-receipt rollback stay unchanged.

The focused `tools/dependencies/test_update_apishared.py` fixture executes the
actual updater and shared filesystem transaction with controlled game, Git,
lock and ABI boundaries. It covers partial writes, completed renames that throw,
final ABI, receipt and journal failures, a game appearing after lock acquisition,
foreign files/receipts, exact rollback, legacy proof and dirty updater refusal.
Those temporary-file checks do not establish process-death recovery, power-loss
atomicity, real lock/process behavior, native activation or gameplay acceptance.
## Coordinated cohort: APIShared, Script Extender and dependents in one command

`tools/dependencies/apply_dependency_cohort.ps1 -Manifest <cohort.json> -OutputRoot <fresh dir>` orders
the two maintained updaters under ONE outer install lock (their own lock requests nest): first
`update_apishared.py install`, then `update_script_extender.ps1 -DependentBundle`. `-DryRun` runs every
check without a game write: package digests (SE against the official registry, APIShared against its
provenance), installed baselines and dependent preimages, SE currency, both installers' own dry runs, the
SE compatibility gate for the final cohort (candidate SE + APIShared DLLs + dependents) and for the
intermediate cohort (installed SE + new APIShared), and a fingerprint of every file under BepInEx core,
config, patchers, plugins and tools plus the SE root files. A failure after the first write restores the
previous cohort and requires the install to equal that fingerprint again, else the lock is retained.
`-Rollback -CohortReceipt <COHORT_RECEIPT.json>` undoes a completed cohort through the SE transaction's
durable prestate restore and the APIShared receipt rollback, then requires the fingerprint again; it
refuses before writing when files outside the cohort changed since the install (silent self-test runs put
their changes back, an ordinary play session does not). For a game copy (`-GamePath`, the rig or a
fixture), APIShared receipts go to `<OutputRoot>\apishared-receipts` (`APISHARED_RECEIPT_DIR`) instead of
`runtime/dependencies/apishared`. The author's go naming both versions is still required for the live game.
