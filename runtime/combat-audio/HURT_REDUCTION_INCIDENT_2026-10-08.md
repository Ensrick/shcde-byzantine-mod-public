# AUD-01 / GitHub #34: restore the nonfatal hurt reduction

**PROPOSED, not installed; issue OPEN.** The correction is one configuration
value, `NonfatalMeleeHurtPercent = 100` to `10`. No runtime/sound-bank replacement
is needed on the inspected SE 2.14.0 installation. Current dependency currency
and another chat's active game-install lock block deployment.

## Author report and contract

The author reports constant injured “ow” noises and lost reduction, then asks:
“Can you attempt 34? I wonder if SE updates broke it”.

The historical 25% trial worked but was too frequent. The following requested
trial was 10%, still awaiting listening acceptance. Keep occasional nonfatal
vocal reactions across native and Byzantine troops; preserve death reactions,
weapon/wood sounds, speech, damage, animation and native random state. The
existing config also controls the separate projectile filter; its acceptance
remains AUD-02/#35, not silently closed by this melee correction.

## Baseline and causal evidence

| Evidence | Observed result |
|---|---|
| Installed combat DLL | 0.2.0; SHA256 `8f383ba725b3ff6ddccc3835ead6c21f060033716c159396a36f2a5912c69839` |
| Installed SE | 2.14.0.0; SHA256 `ef943914b24cf1eec313ff427e9f34f7cbe8711d1437bc106ab853e4638dea9b` |
| Native DLL | SHA256 `fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2`; hurt function RVA `0x196D30`, length `0x24D`, all eight unwind fragments match |
| Config and preserved logs | 100%; explicitly “native melee and projectile hurt routes left unhooked” |
| Historical release |October 4 v0.2.0 reset deliberately changed default to 100%; this predates the SE 2.14 update |
| Whole-install ABI |25 installed assemblies link against SE 2.14.0; five existing native-site warnings. No melee-hurt-site overlap is reported |
| Actual installed CLR JIT |47 methods compile; zero binding failures. Four Unity-environment limitations concern swap methods, not the melee filter |

**High-confidence cause of the inspected inactivity:** the effective 100% setting
returns before hurt hooks attach. Evidence does not attribute this regression
to the SE update. Passing ABI/JIT alone is insufficient, so the actual installed
filter was exercised below. The historical setter also rejects the current
`byzantine_combat_audio/2` receipt because it only accepted `/1`; that is a
separate reproduced deployment-control defect, not the reason the game has 100%.

The earlier audio audit preserves the author's ordinary game session. The new
plan preserves current config/DLL/log/journal and hashes protected plugins,
core, patchers, configs and native binary. The current other-chat session is a
batch-mode Tweaker self-test, not new author listening evidence. Raw personal
paths/logs/binaries remain in ignored local plans; historical receipts remain
unchanged.

## Actual installed/native RED and GREEN

`hurt-checks/HurtChecks` loads the **installed** combat DLL and installed SE,
invokes the actual guarded `MeleeHurtRoute.Install`, executes the actual native
hurt function in a private executable memory copy, and calls through its real
PolyHook detour/trampoline. It also exercises actual detach and patch-conflict
refusal. It does not rebuild or substitute the production filter.

Only two boundaries are controlled: the native positional sound callee counts
requests instead of playing audio, and a deterministic private RNG supplies
rolls 0..99. Native/managed function bodies, structure guards and callback logic
are the shipped code. The cloned function cannot write into the running game.

- **RED:** native unhooked baseline forwards 100 of100 vocal requests, matching
  the production 100%-config early return.
- **GREEN:** the installed filter at 10% forwards exactly 10 of100 controlled
  attempts. Zero and100% controls forward 0 and100 respectively.
- **91 checks pass:** male/female/native/carrier vocal cases, all seven wood
  types, zero/low-health and flagged/uncrewed silence, unchanged unit memory,
  sound coordinates, exact byte restoration after detach, and conflict refusal
  without overwriting another patch. Build: zero warnings/errors.
- Existing production policy/pack tests also pass; native DLL/function audit
  passes. These do not certify sound quality, native caller coverage, actual
  death-function execution, all other live mods or audible game playback.

## Narrow correction and deployment regressions

The existing setter is updated to accept the historical receipt families and
delegate to `configure_hurt.py`. It changes only the digits in the single
`[Audio]` hurt-percent value, preserving UTF8 BOM/newlines/comments and the
bow/sword settings. No combat DLL, default, spear pack, other sound producer,
dependency or historical receipt is overwritten.

Plans preserve baseline evidence and a reviewable candidate. Apply requires
committed exact source, a closed game, the shared installer lock, current SE,
unchanged baseline/protected hashes, the actual installed/native probe and
whole-install AbiCheck before/after. The write is atomic, has an exact config
backup and a separate receipt/journal entry; a failed post-write gate restores
the prior bytes. Changed inputs require a new plan.

**14 transaction regressions pass** on disposable fake-game folders. Their
process/currency/source/probe/ABI boundaries are explicitly stubbed: success,
exact-only edit, BOM/newline preservation, ambiguity/wrong-section rejection,
running-game refusal, current/late dependency failure, dirty source/probe
failure, other-owner lock preservation, changed config/DLL/SE refusal,
candidate tampering and failed-post-ABI rollback. These fixtures prove the
transaction safeguards; they do not substitute for the 91 actual installed
filter checks or author listening.

## Promotion blockers and verification

The fresh official release check identifies **2.14.1** as latest, installed
**2.14.0** as outdated. Per `DEPENDENCY_MAINTENANCE.md`, outdated dependencies
block promotion. A dependency swap needs its reviewed compatibility bundle
and the author's go; this correction does not perform one. Another chat also
holds the shared install lock and is repeatedly running Tweaker tests. No live
file has been changed by this investigation. Replan/recheck after that work and
the maintained dependency stack settle; never apply a stale plan.

After a permitted installation, the author's next ordinary launch must log
`Melee hurt filter active: 10%` without unavailable/disabled callback warnings.
Collect that session ourselves. Author checks: isolated native and Byzantine
melee, a crowded fight, occasional pain at the new rate, preserved weapon/wood
impacts and kill/death reactions, and save/load. Female/native silent cases
remain part of the acceptance matrix. Projectile activation/listening remains
separate. Close #34 only after the current installed version passes its scope
and the author explicitly accepts the in-game result.

Self-audit: Sol (ChatGPT Codex), 2026-10-08. Not an independent review. No new
runtime detour implementation or native memory writes into the game are
proposed; private probe boundaries, installed bytes, failed contract and
remaining live verification are explicit.
## Later installation - 2026-10-08 17:06 CDT

After the author asked to install, the game was closed and the lock free.
Sentinel had installed the authorized official SE2.14.1 update through its gate.
A fresh committed-source plan passed dependency currency,91 actual installed
melee/native checks on2.14.1 and whole-install ABI. The guarded transaction
applied only100% to10%, with backup/receipt/journal and post-write ABI PASS23
assemblies/5 existing warnings. Protected plugins/banks/configs/native unchanged.
See [installed receipt](HURT_REDUCTION_INSTALL_2026-10-08.json). Earlier blocker
and diagnostic observations above remain historical; no game launch or input
was used. Next-start activation/log capture and author listening remain pending.
#34 and separate #35 are OPEN.
