# Maintained dependencies are a release prerequisite

Author requirement, October8, 2026: “we MUST make sure we always have SE
up-to-date as part of our process from now on” and “Dependencies have to be
maintained.” This applies across this project's runtime components.

Check dependency currency before changing an API/native-hook integration, before
a committed build, and immediately before deployment. Record exact installed
versions/hashes, official release authority and check time. Unknown or outdated
status blocks promotion; do not silently use a cached page or a local checkout
HEAD as proof of the latest release.

## Dependency inventory and update policy

| Dependency | Authority and maintenance |
| --- | --- |
| Script Extender | Fresh official GitLab stable releases API. Install the complete official package, verifying its published archive checksum and members. Compare installed assembly version and hash; match supported game build. |
| SE-bundled RedBird, R3, Noesis, Lua, native helpers and preloader | Maintain as the official SE bundle. Replacing one DLL from an unrelated newer package does not establish a compatible stack. Verify package signatures/manifests and preserve config. |
| BepInEx / game bootstrap | Check the game's supported distribution/channel and official release notes during dependency review. Maintain the current supported stack rather than mixing incompatible major versions. Record its version/hash separately. |
| Game/native library | Record game build and native binary hash; re-audit offsets/hooks when they change. Supported-game metadata is a gate, not evidence of working callbacks. |
| Shared mod APIs / companion plugins | Record actual deployed versions/hashes and owner release notes. Check declared required versions and readiness; preserve unrelated installations. Dependencies without a version authority remain explicitly unknown until inventoried. |
| Build/test tools and third-party packages | Use declared/pinned versions and lockfiles where available. Check official stable/security releases when maintaining the owning component; rebuild and test compatibility before changing the pin. |

Being current and being compatible are separate gates. Keep the maintained
dependency stack current, audit the actual shipped interfaces/hook ownership,
and prove the candidate activates on it. If the latest supported release breaks
our integration, fix/review the integration rather than concealing an outdated
dependency or claiming the update itself repaired gameplay.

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
2. While the game is closed, back up the owned package and config outside plugin
   scanning folders. Apply the complete bundle. Never close/launch/control the
   game or update loaded modules to bypass this condition.
3. Keep user configuration and other plugins unchanged. Verify every installed
   package member and protected fingerprints. Preserve rollback and a separate
   dependency receipt; historical mod-build receipts stay immutable.
4. Re-run currency, rebuild dependent candidates against these exact inputs,
   and run ABI/identity/startup/coexistence tests. Discard stale staging plans.
5. On the author's next launch, collect actual startup/capability evidence.
   Installation/current version alone does not establish working features.

`tools/dependencies/update_script_extender.ps1` implements the guarded official
bundle swap with rollback, unchanged existing config, package-member checks and
protected plugin fingerprints. Run with PowerShell7, exact verified package and
baseline hashes, fresh backup/output paths. It performs no game launch/input.
If the author starts the game during replacement, it stops further writes and
retains the backup for recovery once the game closes. It cannot lock out the
author's launch; never report runtime activation from this installation check.

## Coverage and remaining adoption

SE has an executable currency gate and scoped release integration. Maintenance
of the other inventory entries is mandatory procedure; automated official-release
checks and rollout into every companion installer remain open work. Do not
report those dependencies as current merely because SE is current. Record the
actual review state for each candidate's required stack.
