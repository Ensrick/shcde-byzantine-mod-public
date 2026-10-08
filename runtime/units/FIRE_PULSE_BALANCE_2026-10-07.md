# F-05: smaller contacts at 0.1-second intervals

Author's latest specification: “damage every 0.1 second totaling enough to kill
a spearmen in just about 1.2 seconds.” This supersedes 3000HP every six ticks,
the intervening proposed500HP-per-tick plan and the prior maximum-range Slave
release-to-death bound. The500HP plan was not implemented or installed.

## Current contract

- **834HP every four simulation ticks** (40 updates/s:0.1 simulation seconds).
- Local `CrusaderDETweaker_Units.toml`: Spearman Health=-1, default10000;
  `UnitHealthMultiplier=1`. Twelve contacts remove10008 raw HP; a10000HP
  Spearman survives eleven with826HP, then dies on contact12.
- About1.2s of continuous flame exposure. Travel and initial aiming windup
  precede exposure; first-loss-to-death timing can be1.1s due to pulse alignment.
  Existing resistance/aura, custom HP and leaving the cone alter live survival.
- Keep the seven-tile eight-facing gun-aligned widening AoE, native burn/death,
  90% Siphoner resistance, ignition window/chance/caps, no custom attack audio.

The requested change reduces raw DPS from20000 to8340 and spreads damage into
smaller contacts. It does not change particle emission rate or add audio cues.
Four-tick scans replace six-tick scans (1.5x scan frequency); no new pool, native
hook, memory write, save field, dependency or logging queue. Existing first16
contact/first8 visual/miss diagnostics remain capped. Ground-fire checks retain
their deduplicated original143-tick windows and half-enabled policy, not a fresh
roll per damage update.

## Preserved rejected policy

Read-only collection20:15:43 America/Chicago, all five before/captured/after hashes
stable; raw files under `_work/fire-siphoner/incident-20261007-rapid-pulses-r1`.
Installed0.1.53 DLL:
`9FFA80BD6C8EFD843AAC2E9C2F0A4EA22E56E11A63CFA803A494EC7FA1F91DD7`;
log `5465B50CD3A2849F916999E9815076EF73A4914D6A37E189199C5083DC2B4710`;
receipt `2A062BE86FFC9AED34B71D1A796885ADCAE620608CA434C5E5FBE520C9C010F9`.
The log confirms0.1.53 startup3000-per-six-tick policy. Author rejected that
coarse policy; this is a balance/cadence refinement, not new evidence that its
fixed gun direction failed. F-04/F-05 stay open pending corrected live results.

Actual captured0.1.53 binary RED before production edits:
`FAIL actual production pulse: 0.1 second, twelve contacts kill 10000-HP Spearman`.
Regression checks compiled pulse/damage constants and retains gun alignment,
cone, identity/cancellation and no-audio checks. Production preflight tests
twelve-hit survival. Isolated native harness now includes12 sequential834HP
contacts on the SAME synthetic Spearman record (native type24 from installed
extender metadata), checking health history, final healthbar/death/attribution.
All17 native cases pass. Managed hook and victim setup are simulated; this is
not proof of live Spearman health or timing in the author's current scenario.

Self-audit: Sol against ENGINEERING_REVIEW/FAILED_CHANGE_REVIEW. Only existing
cadence/damage constants and their startup/receipt/tests change. Protected
native attach/detach, other-unit methods/layouts and assets remain gated by the
scoped committed export. No new native ABI/identity/detour concern found. This
is not an independent audit or author acceptance.

## Deployment / review

Candidate0.1.54 builds over exact installed0.1.53. Final checks/deployment state
belong in `release-receipts/fire-stream-candidate-0.1.54/checks.json`. Never
replace files while the game is running; never launch/close/control it. No source
or art from other chats is rebuilt incidentally. Later releases must preserve
these changed constants or rebase their snapshot.

Author QA: continuous direct damage in small0.1s steps; full-health Spearman
roughly1.2s exposure before ground fire matters; multiple enemies in the fixed
cone; moving targets do not pull the stream off the gun. No extra attack sounds.

## Tested candidate, not installed

Committed export `2c5b21933e`: **558** production-binary/geometry regressions,
**404** production checks, zero warnings/errors, **739 unrelated methods /158
layouts** preserved. **17 native cases**, including the same-record twelve-hit
Spearman test. Candidate DLL:
`ED50256E9AF18923BACC5BC64A9B42744B7F679F80C1556B678382260D6DB503`.
Installer stopped at its initial game-running guard before any file mutation.
Installed DLL still hashes to the0.1.53 baseline above. State: **STAGED / NOT
INSTALLED / AUTHOR QA PENDING**. Install from the preserved committed plan when
the game is closed; if another release changes the baseline, rebase/audit first.

Health configuration evidence, read-only:
Units TOML `5C364E0F8DCB40DFF75C5251E847C5FA3A08421379C1738C3BD8AC21E238D32A`;
global multipliers `A27EAF4F34934CFBD9589481F3E18BAFAD6FE6E6D475AB0965E6C631B6333C73`.

## Author-requested installation

Installed0.1.54 at 2026-10-07T20:35:23.4856054-05:00 from committed2c5b2193 over exact0.1.53. Installed DLL matches ED50256E9AF18923BACC5BC64A9B42744B7F679F80C1556B678382260D6DB503; **404 post-install checks pass**. Installer verified protected units/assets/plugins/config unchanged and retained rollback `runtime/units/backups/20261007-203521-fire-stream-incident`. No game launch or desktop input. Source/native/offline evidence above retained; author live acceptance still pending. Later shared releases must rebase on installed0.1.54 and use a new version to preserve this pulse update. See `release-receipts/fire-stream-candidate-0.1.54/installed.json`.
