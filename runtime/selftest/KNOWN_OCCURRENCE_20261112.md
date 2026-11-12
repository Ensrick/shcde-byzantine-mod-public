# Issue 66: known-log occurrence accounting

**Source candidate 0.1.10: managed regression, committed net481 build, binding and managed ABI qualified. Installed Mono verification remains pending.**

The old `SelfTestRun` reused/suppressed a disk verdict when listener source/level/text matched. Equal text does not establish a shared emission: an old pre-listener disk event plus a new unflushed event is indistinguishable from one event delivered to both transports. A second identical listener error could therefore escape the real `max_lines` budget. This investigation does not attribute the BR refusal, Animals SE refusal or native AV to that accounting defect.

The qualified change touches [KnownIssues.cs](src/KnownIssues.cs), [SelfTestRun.cs](src/SelfTestRun.cs) and the existing [KnownIssuesTests.cs](../../tools/selftest/GuardTests/KnownIssuesTests.cs). The run-local production seam uses positive disk-entry/listener-sequence identities within their respective snapshots. Distinct entries in either origin still exhaust the real matcher budget. Covered cross-transport overlap without shared identity becomes required SKIP/INCOMPLETE; definite unapproved or over-budget records remain FAIL, which takes precedence over ambiguity. Delayed callbacks beyond read-end receive the same conservative treatment. Ambiguity diagnostics contain locators/reasons without another exception quotation. LogCapture, subscriptions, disk reads/flushes, scheduling, hooks, sound and known_issues.json are unchanged.

There is no public API change. Diagnostic behavior deliberately changes: a previously accepted ambiguous match can become INCOMPLETE. Consumers must not reinterpret that as known-issue acceptance. The existing KNOWN evidence grammar remains for actual covered records. Raw historical runs remain unchanged.

## Actual qualification

The original GuardTests project compiled the real matcher/merge seam and existing fixture. The RED seam extracted the old disk/cache/census/late accounting without changing ordering or budget effects; candidate and baseline used identical caller wiring and fixture bytes. SelfTestRun's Unity lifecycle is **not** executed by this managed fixture.

| Actual result | Full suite | KnownIssues group | Raw fixture exit |
|---|---:|---:|---:|
| Preserved old-accounting RED | 970 PASS /12 expected FAIL | 60 PASS /12 FAIL | 1 |
| Candidate GREEN | 982 PASS /0 FAIL | 72 PASS /0 FAIL | 0 |

All 30 new merge evaluations passed in GREEN; the twelve expected RED failures were matched exactly, without accepting other failures. Both builds captured 29 Csc sources (27 manual/2 generated), 169 references and 2 embedded resources; 214 unique compiler inputs had matching pre/post hashes bound to the reviewed files. Intermediate/final DLL bytes matched. Candidate fixture DLL SHA256 `0fb0e214de465371d112f6a9edaebf30b89cd08c50e4c4b24cd841e7fd3b6e20` is a desktop fixture, **not** an installable harness. Root's candidate-build Job peaked at217387008B; candidate-run Job at57974784B.

Guarded receipts in the private framework-plan evidence store:

- `evidence/contributions/issue66-preserved-red-q3-20261112/RESULT.json`: `46c74eed46eb58ed5de90dd460c3ecebdddc94e5acf5ded591c0656ad3899084`.
- `evidence/contributions/issue66-candidate-build-q3-20261112/RESULT.json`: `44fe11ba4f51e5689a5512c773ad04236af21dbb97d5a95e6c5d19e0b80ba121`.
- `evidence/contributions/issue66-candidate-run-q3-20261112/RESULT.json`: `2954499c3f9bdb9a6af8420e9a80d60337b014b4ffb05d0164eb0a27f9615e6e`.

Repository-local raw records remain under `_work/issue66-redgreen-20261112-v2/baseline` and `...-v3/candidate`. The separate adopted-RED receipt `...-v3/baseline/adopt.receipt.json` is `bcc2ee5478243075e65f5a79f7ed54073eca5e6364670f6f4fa8ab7e69c8983d`.

## Preserved failures and remaining gates

The first observer extension produced conflicting path/hash metadata after a successful compile; its audit remains failed. Corrected pairing and the actual SDK analyzer-selector ordering passed a separate capture-only check and the next actual build. The RED fixture then ran correctly, but its wrapper attempted to decode non-control console bytes as UTF8. That failed receipt remains false (`b7cc8745...`). Q3 accepted the preserved raw RED through exact ASCII control records in a separate file-only receipt; it did not replay the baseline or rewrite its failure. Complete raw stdout remains unchanged (`8236c8c2...`).

A separately admitted installed Mono run remains pending; completed static checks are recorded below. The desktop fixture does not establish original BepInEx listener ordering, a disk flush watermark, complete pre-listener coverage, uncapped capture, atomic transport correlation or a complete physical emission count. It cannot turn unknown overlap into identity. No game, installation, performance improvement, visual/audio acceptance or issue-completion claim follows from this offline result.

## Committed production-harness qualification

The original net481 project built from exact commit
`b556ee0ceaeb5d9b58e2ef44ce60e172e199bc1e`: all 51 regular export files matched
raw Git blobs. Actual Csc consumed 47 manual and 2 generated sources, 132
references and no embedded resources; 186 compiler inputs had exact pre/post
hashes and intermediate/final DLL bytes matched. Build: **0 warnings, 0 errors**.
The artifact is 613,376 bytes, SHA256
`b92cc6956d5d33deaf0edbbfb262c737009d35b1bbed803157467d5442a41b8f`.
Its version is 0.1.10.0 with the exact commit in InformationalVersion.

Maintained BindingCheck found **172 targets**. Maintained AbiCheck returned raw
exit 0: **1 candidate, 0 broken, 0 errors, 0 warnings**, resolving installed
SE2.14.3. This is an explicitly OUTDATED control while the staged newer version
awaits its separate decision. It does not establish dependency currency, native
coexistence, feature activation, deployment or installed Mono behavior.

Two observer failures remain preserved. The first export inherited Git's
core.autocrlf and produced CRLF instead of raw blob bytes; the size/hash gate
stopped before Csc. The successful export used command-scoped
`git -c core.autocrlf=false -c core.eol=lf archive`, without a persistent config
change or post-export normalization. The passing ABI tool then hit a wrapper
comparison of uppercase versus lowercase SHA text. A separate file-only audit
validated only well-formed hexadecimal hashes case-insensitively, rechecked
full input/export/compiler bookends and accepted the raw tool result. The
original failed observer receipt remains false; no build or tool was replayed.

Private guarded evidence: `issue66-net481-build-v2-20261112`,
`issue66-net481-bindings-20261112`, `issue66-net481-abi-20261112` (original failed
observer/raw successful tool), and `issue66-net481-abi-readback-20261112`.
File-only readback artifact SHA256:
`0e06d888a68c04a22b7e0fb3c360d7d298c67727eb3098bc026136d48f27ea80`.
No file was installed and no game or native rendering process was launched.
