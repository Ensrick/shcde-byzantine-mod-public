# F-07 production startup repair

State: committed and offline-tested, NOT INSTALLED. Current readback at17:23 CDT
on October8 is installed0.1.58 with SE2.14.1. It retains the old .57 Fire code and
fails at the same planner196280 guard. The .59 diagnostic's .57 baseline is now
obsolete. See [current failure and Claude hand-off](CLAUDE_FIRE_SIPHONER_HANDOFF_2026-10-08.md).
The earlier .57 capture and tests below remain historical evidence; none asserts
in-game acceptance. The earlier pending SE update approval is superseded by the
Sentinel chat's verified official2.14.1 installation.

Read the [post-ABI failure audit](../../docs/incidents/2026-10-08_FIRE_POST_ABI_REPAIR_FAILURE.md).
Follow [FIRE_RELEASE_QA.md](FIRE_RELEASE_QA.md) before promotion or author testing.
The audit reproduces a pristine-live-byte check failure at 196280, where the required
Script Extender move-order hook was already installed. Combat construction
aborted before projectile/tick subscriptions, leaving native grenades active
behind a custom body and cosmetic flame. ABI compatibility did not activate it.

## Correction and protected scope

`FireSiphonerPlanner` calls the public, typed SE move-order wrapper and keeps its
signed 64-bit return. It validates the named hook and pinned manager, preserves
Pre/Original/Post processing, and never bypasses that event chain via Original.
`FireSiphonerRange` stops treating this dependency-owned callable route as our
exclusive patch. All native disk/hash/layout pins remain; live guards protect
our four exclusive patch sites, including the range entry 19B630.

Independent review also reproduced an identity/order defect after SE callbacks:
a listener could redirect the planner, cancel the order or recycle the source,
yet a positive result still forced the original source into walking state101.
The correction must authorize this state write only for the actual unchanged
requested path and a freshly validated source/target/order after callbacks.
Event forwarding alone is not evidence that our unit received its intended path.
The legacy `native_plan` diagnostic reports the final effective SE result,
including Post observers. It does not expose the raw Original return or prove
a newly generated path. An unchanged, already valid path to the requested tile
may be resumed; actual traversal remains a separate live check.

The release overlays only Range and Planner on the exact installed source
snapshot. Compiled scope checks require Combat, damage, aim, flames, other units,
Garrison integration, metadata-normalized unrelated methods and dependencies to
remain identical. Art, configuration, voices, balances and withdrawn custom
attack sounds are preserved.

## Executable regression and release gates

`fire-startup-check` maps the pinned game DLL into its own process, installs the
real SE planner/projectile/ignition hooks, then executes actual compiled Range,
Flames and Combat constructors and registered SE/R3 event dispatch. The failed
installed 0.1.57 constructor reproduces 196280; the candidate must pass the same
fixture before the release can proceed.

It covers both grenade types, exact/recycled/dead/stock identities, disabled
identity provider, multiplayer, missing visuals, queue/burst limits, map reset,
cancellation, disposal and partial-subscription cleanup. Planner tests exercise
the actual SE wrapper's full return, mutated/skip events, native forwarding and
dependency withdrawal. Native-range and burn suites separately execute pinned
instructions in Unicorn, with external callees/managed boundaries disclosed.

These are offline fixtures. Map/unit/tick state and selected native callees are
synthetic, the native hash cache is populated only after independently checking
the pinned file, and Unity rendering and actual map/path traversal are not
executed. The production plugin wiring is preserved by compiled scope checks;
the entire Unity/SE startup sequence still requires evidence from the author's
launch. No test launches or controls the game.

The committed descriptor names required scenario IDs. The installer checks
hashed receipts for startup, planner, incident, native-range, native-burn, scope,
candidate ABI and production checks, plus an independent review of the exact
candidate/source/SE. Every check receipt binds its raw output, producer file
hashes, actual command arguments and checked zero exit status. Python optimization
cannot disable raw-result validation. It rejects diagnostic builds, stale environment/dependency
inputs, missing scenarios and helper/installer bytes differing from the source
commit. An assertion total alone no longer authorizes installation.

Only one writer holds the shared install lock. Candidate and whole-install ABI
gates run before replacement, after writes and after any closed-game rollback.
The transaction is journaled and retains previous bytes and evidence. An author
launch during replacement forbids further writes, including unsafe rollback;
recovery remains pending until the game closes.

The final installer has 39 isolated failure/rollback fixtures, including stale
producer files, malformed evidence, dependency/environment races and a game
launch during replacement. These use fake installations with controlled
process/currency/ABI boundaries; they do not establish live-game acceptance.

## Current staged result

The exact committed export passes 118 actual production composition cases,
4,542 geometry assertions and 23 native instruction cases. Scope validation
preserves 821 unrelated methods, 172 type layouts and 19 other references. It
permits only the pinned SE 2.14.0 to 2.14.1 reference transition; 26 metadata
validation cases and a separate independent review cover that exception.

These final checks use a physical read-only snapshot with the verified official
SE 2.14.1 bundle, existing configurations and no game executable or junctions.
395 production checks pass there. The earlier actual-install run passed 407;
the difference is 12 optional stock EnglishSpeech/Troops filename-mapping checks
whose source files were not copied into the fixture. All 12 passed on the actual
install, and their compiled voice code is unchanged. The sanitized committed
review record is [committed-checks.json](review-evidence/fire-planner-0.1.59/committed-checks.json).

The real-install export correctly rejected settings/log changes while the author
tested. The frozen plan is explicitly unpromotable. The SE update has since been
installed by Sentinel along with units0.1.58. Rebase the correction on the
then-current shared installed source, preserve that release, and rebuild with
the game closed. Obtain a fresh exact-candidate review and run the guarded
installer. No game/dependency/config bytes were changed by this repair chat.
Keep the author acceptance issues open.

## Next live review

After a fresh current-stack build and guarded versioned install, the author
tests a Fire Siphoner against a nearby stock Spearman, an enemy between two
facings, and a target outside seven-tile reach. Confirm stream rather than
grenade, direct contact damage, approach into effective range and cancellation.
Compare a stock Fire Thrower and leave attack audio withdrawn.

Collect that session without game input. Require `fire_session_gate.py` startup,
release, contact and approach results for the exercised scenarios. Record the
actual installed version/hash and author's verdict separately from offline
passes. F-04/F-05/F-06/F-07 remain open until their applicable live checks pass.
