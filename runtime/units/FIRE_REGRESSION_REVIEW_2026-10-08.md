# Fire Siphoner 0.1.55 regression review

Date: October 8, 2026. Issue: F-07, linked to F-04/F-05/F-06 and U-FIR-02.
State: **0.1.55 installed / FAILED author review. Audit complete; no corrected
gameplay release installed by this review.**

The regression is explained: a new guard rejected a movement function that the
required Script Extender intentionally hooks. That exception prevented the
custom combat backend from starting. The visual observer survived, while the
native Fire Thrower continued throwing grenades. The correct committed DLL was
installed; the defect was in its startup assumptions and our release coverage.

## Review scope and experimental intent

Author report: “He's back to fire thrower attacks.” The author requested an audit
and safeguards, while explicitly keeping this unit's functionality experimental
and subject to change. This review evaluates the unintended loss of the latest
stream prototype, not compliance with an immutable historical unit design.

The most recent intended prototype has a separate 2D flame effect, continuous
contact damage, fixed eight-facing gun direction, widening area of effect,
matching acquisition/contact reach and approach toward an ordered target.
Seven tiles and 834 HP per four ticks describe the failed release's parameters;
they are reproducibility inputs, not permanent design commitments.

| Requirement for this incident | Evidence / result |
| --- | --- |
| Preserve custom stream combat while adding reach/pursuit | FAILED: combat constructor aborts before interception registration. |
| Tagged Siphoner replaces carrier grenades | FAILED: author report and explicit native-grenade fallback log agree. |
| Work with the installed Script Extender | FAILED: its expected movement detour is rejected. |
| Leave ordinary Fire Throwers and other units native | No identity leakage demonstrated; preserving their code is narrower than proving coexistence in game. |
| Preserve withdrawn custom attack audio | No new attack audio introduced; reopening it is outside this incident. |
| Record installation separately from runtime/author acceptance | Installation remains factual; current live review is FAILED. |
| Allow future mechanics/tuning changes | Each candidate freezes its current contract; approved changes revise that contract rather than becoming defects. |

## Evidence and provenance

Captured at **2026-10-08T06:01:57.566585-05:00** by the read-only collector. Each
file's before/captured/after hash matched; the log did not change during the
collection. No game restart, process input or desktop control occurred.

| Input | SHA-256 |
| --- | --- |
| Installed/captured ByzantineUnits.dll, 0.1.55 | B94B1B68C882DC04BDF9395888B731DE457AC9B526DEF7B83C6FC3F68CA2D08E |
| info.json | BA0A7688FF2B1A298F058D1175FC24C7103E450F461146D2FC1356D651D1EF53 |
| Current installed receipt | D483BAD754CC5C923F15C61702AE355959F1E3C0665A50402E92F6433C71CF10 |
| Captured session log | 2688D1DCBB894AB4C6C74C9E8F5912D12FBDE6836ABC83E7390157B65A5EFEE9 |
| Current ByzantineUnits.cfg | F02C01D650A100FC6C6D886D0602554E01E6C74BCF201C2C6AA496B6FB810380 |
| Installed SHCDESE.dll, 2.12.0 | D7013CE2C112F0189458DA8D6D2A739D1F05BB05271B6FCA3C10F084AD5A12B0 |

Failed source: `634985346ea5935e435f32f9b9bc70440ff44a0b`.
Installation: `2026-10-08T05:27:47.8813462-05:00`.
Historical immutable installation evidence:
`release-receipts/fire-stream-candidate-0.1.55/installed.json`.
Pre-install rollback: `backups/20261008-052746-fire-stream-incident`.
That backup is the prior installation, not a claim that all its gameplay was accepted.

Raw local capture: `_work/fire-siphoner/incident-regression-20261008-r1`.
Installed-SE decompilation and native planner audit remain local/ignored:
`_work/fire-siphoner/se-bulk-unit-installed-review.cs`,
`_work/fire-siphoner/review-move-cleanup.txt`.
Sanitized durable evidence: `review-evidence/fire-regression-0.1.55/`.

## Proven production failure chain

1. The Script Extender prepares `c_game_unit_issueorder_movehere_hook` at native
   base plus **RVA 0x196280** (captured log lines147/438). Its transaction commits
   **192/192 hooks** at line735. Installed dependency decompilation confirms
   that this method raises Pre, calls Original unless skipped, then raises Post.
2. Our visual subsystem initializes first. The log says “visual armed” at828.
   `UnitsPlugin.Start` subsequently attempts the combat backend.
3. `FireSiphonerRange.cs:67` calls `RequireUnchanged` on the planner entry.
   Lines102–106 compare its first16 live bytes with the original disk image.
   Those bytes cannot match after the expected SE detour has been installed.
4. Log833 records **“Fire Siphoner approach site already changed at 196280”**;
   the stack at834–837 connects Range → Combat → UnitsPlugin. The failure is
   before Range's transaction and before Combat's projectile interception/tick
   subscriptions (`FireSiphonerCombat.cs:58–66`).
5. `UnitsPlugin.cs:243` catches this and retains the carrier grenade. It never
   assigns `siphonFlames.Combat`. The visual observer remains registered and
   captures native Post releases (`FireSiphonerFlames.cs:90–100`). Log1183 onward
   records native releases and a flame drawing, not grenade suppression or
   stream damage. This explains why art can still appear functional.

**Root-cause confidence: high.** The matching installed hash, dependency's
declared hook, address correspondence, exact exception and constructor ordering
explain the observed symptom without a deployment-overwrite hypothesis.
The actual live jump bytes were not read from process memory; the owner/address
is established by the captured dependency log and its installed implementation.

## Ranked findings

| ID / severity | Finding, evidence and confidence | Remediation / verification gap |
| --- | --- | --- |
| R1 / P1 | Expected dependency detour misclassified as an exclusive-site conflict. Range:67/102–106 and captured stack prove startup abort; high confidence. | Audit a supported SE movement route or validate the known chain. Keep rejection of unknown overlap. Test actual validation with expected dependency patches. |
| R2 / P1 | Tests skip the activation stage. Incident-check:12/135 expressly excludes constructors/subscribers/hooks/startup; native harness simulates managed callbacks/planner results; high confidence. | Add constructor/registration and dependency-composition tests using production code with declared boundaries. No direct controller call may stand in for subscription readiness. |
| R3 / P1 | Reach/pursuit initialization is a prerequisite for the entire established combat backend. Combat:58 precedes registration:59; high confidence. | Separate capability dependencies and define degraded behavior explicitly. Optional pursuit failure must not silently become a native grenade attack. Review whether to disable the prototype or retain verified core combat; do not choose silently. |
| R4 / P2 | Visual readiness survives combat failure. UnitsPlugin:223–243 and native Post capture; high confidence. | Publish independent visual/interception/damage/range/pursuit states. An aggregate “ready” message cannot promote the unit. |
| R5 / P2 | Installer requires a numeric check count and scope hash, not named mandatory startup/coexistence suites. Native six-case harness is not invoked by scoped build; high confidence. | Require hashed suite/scenario receipts tied to candidate and dependency inputs. Missing/skipped critical scenarios block promotion regardless of counts. |
| R6 / P2 | Unrelated-method preservation does not prove preservation of a dependent feature. Range is intentionally excluded from the scope comparator. | Keep IL preservation tests, and add behavioral composition tests for the stream backend when Range changes. |
| R7 / P2 | Other native-grenade fallback paths exist: burst-cap64 or failed visual capture can return before suppression (Combat:110/127). Proven code paths; not the cause of this session. | Inject capacity/art failures and specify their degraded behavior. Add bounded rejection reasons instead of silent returns. |
| R8 / P2 | Planner delegate uses int while SE forwarding returns long. Native returns0/1, but SE observers may set64-bit results. Dormant compatibility risk, not this failure's cause. | Match the audited forwarding ABI and define accepted result policy; test Pre/Original/Post and actual command preservation. |

This is our release error: a safety check was added without reviewing the required
dependency's ownership of that exact function. Reporting large test counts
without an activation gate gave insufficient confidence for the next live test.

## Reproduction and what the old tests actually prove

An independent reviewer reran the committed .55 incident-check executable against
the **captured failed DLL** after reviewing the failed session: **4,539 assertions
passed**. The committed production checks also returned **ALL CHECKS PASSED**.
This is a reproducible false-green result for combat activation, not evidence
against the author's report. Geometry assertions and pinned disk bytes can be
correct while their controller never starts.

New `fire-startup-audit/Program.cs` loads the actual captured DLL and executes
its private production `RequireUnchanged` method. Five checks accept the three
pristine entries, reproduce the same exception when the planner entry is
synthetically detoured, and accept the restored entry. It allocates a local
mapped-image fixture; it does **not** execute the full hook constructor, real SE
callback or pathfinding. This reproduces the defective guard assumption without
launching the game. Five passing checks mean **successful failure reproduction**,
not a corrected candidate.

New `checks/fire_session_gate.py` rejects the actual captured session despite
matching .55 bytes/version: startup, interception, contact and approach are all
unobserved/unavailable; visual-only readiness is detected. Eleven parser and
failure-injection tests pass, including stale-session refusal, failed startup
overriding ready messages, missing version, byte mismatch, and distinguishing
native visual releases from actual grenade replacement.

Neither new tool claims a gameplay fix. No corrected candidate RED→GREEN result
exists yet. The startup regression remains open until the same expected-SE
scenario succeeds in a corrected production initialization path.

## Safeguards now implemented and next-release blockers

Implemented by this review:

- Read-only, hash-matched failure capture and immutable historical receipt.
- Actual failed-production guard reproducer with explicit fixture limits.
- Capability-specific session evidence gate; terminal combat failure rejects
  promotion even when general readiness messages and offline suites pass.
- Reopened failure tracking, independent native/dependency and release audits,
  and this written review preserving evolving design intent.

**Required before a correction is installed** (not yet implemented by this audit):

1. Record a hook inventory: exclusive patch sites versus dependency-owned callable
   routes, dependency hashes, ABI, forwarding, startup order and cleanup ownership.
   Never accept arbitrary modified bytes or bypass SE events as a quick fix.
2. Exercise production initialization against expected SE-patched entries and
   injected unknown overlap/partial transaction/subscriber failures. Verify that
   owned hooks/subscriptions roll back and protected native units are unaffected.
3. Exercise release interception through the registered production event route for
   both grenade types, ordinary carriers, invalid/recycled/dead identities,
   multiplayer, map unload/load and missing art/capacity boundaries.
4. Review the chosen degradation contract. Core stream behavior and pursuit need
   independent status; a movement incompatibility cannot quietly redefine the
   prototype's weapon. Emit bounded stage/reason/dependency/RVA information.
5. Add named suites to the committed-export build and verify each structured,
   hashed result in the installer. A scalar `offlineChecks` is not that gate.
6. Independently review the complete native/identity/lifecycle diff. Only then
   build a uniquely versioned committed candidate, preserve the current failed
   baseline, verify protected fingerprints and record rollback.

## QA/QC sequence for subsequent prototypes

1. **Freeze current intent.** Record what this candidate changes, what remains
   experimental, and the behaviors it must preserve. Do not require every prior
   design idea to be implemented; link explicitly deferred work.
2. **Prove the failure and correction separately.** Keep the failed binary's RED
   activation case. The corrected candidate must pass that same case with named
   dependency/lifecycle boundaries. Preserve geometry and native branch tests as
   complementary evidence.
3. **Install is not activation.** Install committed bytes only while closed;
   verify hashes/rollback. Mark INSTALLED, pending startup and author review.
4. **On the author's next launch, check existing logs first.** The agent collects
   them without input/focus. Require exact release identity and combat-ready
   capability with no terminal fallback. If missing, preserve the session and
   stop requesting gameplay comparisons with that failed build.
5. **Smoke-test the weapon before new behavior.** Confirm a continuous stream,
   no native grenade for a tagged Siphoner, and a positive direct-contact damage
   observation. Ground fire alone is insufficient. Verify ordinary Fire Throwers
   retain their grenade attack. The session gate separates these observations;
   the author's result remains necessary for appearance/gameplay.
6. **Then test reach/pursuit.** Distant explicit attack, between-facing edge
   target, moving target, stop/move cancellation, occlusion/height, save/load,
   identity reuse, and resource-cap cases. A positive path-request log does not
   establish successful movement across the map.
7. **Accept or revise.** Record the author's words against exact installed bytes.
   A changed experimental design starts a new contract; unintended capability
   loss reopens an incident. Close only the verified in-scope work, not the whole
   experimental unit because one scenario passes.

## Running the new read-only gates

From repository root, supply captured paths and verified release inputs:

```powershell
dotnet run --project runtime/units/fire-startup-audit/Checks.csproj -c Release -- $capturedDll $gameDir $guardReceipt
python runtime/units/checks/test_fire_session_gate.py
python runtime/units/checks/fire_session_gate.py --log $capturedLog --plugin $capturedDll --expected-version $releaseVersion --expected-dll-sha256 $releaseHash --require startup --out $startupReceipt
```

Use `--require release`, `contact`, or `approach` for their distinct observed
capabilities. Missing samples are unknown/fail, not a pass. These tools never
launch/control the game. Do not fabricate a ready trace to clear a release gate.

## Review sign-off and remaining work

Primary review: Sol (ChatGPT Codex). Independent read-only reviews:
`range_native_review` (native/dependency ownership, constructor failure and
planner compatibility) and `release_test_review` (export/install gates, coverage
boundaries and fresh false-green reproduction), October8. Their findings are
included above; neither reviewer deployed a change.

The audited .55 gameplay is still failed. The next implementation must repair
dependency-compatible startup and its activation tests before pursuing further
flame tuning. A last-good rollback is preserved, but not applied during this
evidence review. No additional live test is requested for this same failed build.

## Dependency maintenance addendum (author requirement, October8)

The author requires maintained dependencies and an up-to-date SE before work,
build and deployment. The official stable2.14.0 release was published at
2026-10-08T10:18:20.232Z (05:18 Chicago), before the .55 build/install; installed
2.12.0 was therefore outdated. This is an additional process failure. It does
not replace the proven hook-ownership cause or establish that a dependency
upgrade fixes Fire Siphoner activation.

See [official2.14.0 release](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/v2.14.0)
and [the mandatory maintenance guide](../../DEPENDENCY_MAINTENANCE.md).
Committed tools now check fresh official stable releases, bind build/install to
the actual SE hash, and refuse unknown/outdated dependencies or stale plans.
Fifteen policy cases and three isolated bundle-update scenarios passed. The
integration fixture explicitly stubs only process inspection; real package
authority/checksums and replacement/rollback are exercised on fake directories.

The complete official2.14.0 bundle was installed while the game was closed,
after independent review and package-checksum verification. All package members
were checked; configuration and other plugin contents were preserved. Rollback
and a separate dependency receipt remain available. No game was launched.
The current-version receipt and update evidence are in
`../dependencies/review-evidence/se-2.14.0-20261008/`.
Runtime activation, signature validation by the new preloader, and corrected
stream coexistence remain unverified until the author's launch and a corrected
candidate. Other required dependencies have mandatory maintenance procedure;
their automated inventory/currency checks are not claimed complete.

A separate chat installed Vanguard0.1.56 during this review. Its historical
build receipt remains unchanged, including its then-current2.12.0 dependency.
That release is not a Fire Siphoner correction. Subsequent candidates must use
the actual updated dependency stack; source receipts are historical records,
not substitutes for current installed-file checks.
