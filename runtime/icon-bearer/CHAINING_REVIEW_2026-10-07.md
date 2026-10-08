# Icon Bearer: attack orders, continuous combat and corrected size

Incident I-05/I-10; size revision I-07; approved playback speed I-08.
Review date: 2026-10-07. Reviewer: Sol (ChatGPT Codex), **formal self-audit**.
No independent review or current-version in-game acceptance is claimed.

## Author's result and current contract

The author reports on installed 0.1.3: "Strange delays between the attack
animations where he just stands, it should chain continuoulsy from attack
animation to attack animation" and "I can't give an attack order because he's
based on the healer." These requirements **FAILED live review**. Separately:
"He's a bit too small now, maybe just 5% smaller than he was before. The attack
animation speed is good." The 15% reduction is superseded; the playback speed
is accepted. The whole unit remains unaccepted.

| Trigger | Required behavior | Protected behavior / limits |
| --- | --- | --- |
| Exact selected local Icon Bearer, enemy right-click | Native enemy attack cursor and AttackUnit order are available despite carrier 79. | Stock-only Healers, foreign/uncontrollable/dead/recycled units, incomplete identity and multiplayer retain native eligibility. |
| Valid enemy remains in continuous melee | Complete windup, contact and recovery chain directly into the next attack. No extra standing-idle interval or settled-pose hold between actions. | Native targeting, cancellation, death and movement still govern. Stop, target loss or out-of-range movement may legitimately end combat. |
| Attack playback | Keep the approved 1.35x rate within each active action; exclude only its settled tail. | Do not cut the strike/recovery or speed up contact damage. No audio implementation in this correction. |
| Exact Icon Bearer's world rendering | 95% of original pre-shrink 0.1.2 width/height, consistently across actions. | Original atlas pixels, pivots, masks/materials, scene/cloth caches, UI icons and other troops unchanged. |
| Default travel / persistence | Existing Crossbowman-speed walk, aura, voices and exact identity survive. | No shared carrier table/selection-counter edits, carrier spoofing, save schema or unrelated owner-DLL rebuild. |

## Preserved failed installation and evidence

Failed baseline: 0.1.3, source
`2d8f133257801baf8f6e7cbe0b2f3dd24606c24d`, installed
2026-10-07 19:10:26 Chicago. Controller DLL SHA-256:
`7A7B8653A75E1BB3E7B345F69F49E340166CF8D5FCBC368883BDE1A2ADA1633B`.
Owner DLL SHA-256:
`506F3F6BF45186C5476E18A096BC29CA71305301F99C32EB16C7318EEB575665`.
The receipt, actual session log and read-only audit were preserved locally in
ignored `out/chaining-014/` before corrections/install. Exact initial copy time
was not recorded; do not infer it from copied mtimes. The sanitized
[evidence inventory](chaining-evidence.json) records file hashes and a later
comparison: the live log changed after the initial snapshot, so that first log
may be incomplete. A later closed-game snapshot was preserved and remained
unchanged during its collection. No restart or game launch was used.

The baseline audit matches all seven owned installed hashes and reports
`WALK_ROUTE_OBSERVED`, not acceptance. Its session includes attack painting and
later idle. It did not record target/counter/delay, so those particular idle
rows do **not** establish whether a valid target remained. The author's gap
report, the reproduced native order rejection and the atlas-tail finding are
distinct evidence, not interchangeable claims about a specific live frame.

## Findings and narrow correction

| Severity | Finding / source | Evidence and confidence | Correction / remaining gap |
| --- | --- | --- | --- |
| High | Healer-only selection query `1969B0` still reports carrier 79; enemy-cursor routine `08C5F0` rejects orders. Previous controller only addressed automatic combat. | Real pinned baseline native cursor rejects selected exact Icon Bearer; high confidence in this reproduced defect. | Hook only the 51-byte query, forward native first, exempt exact selected living local controllable Icon Bearer when native returns Healer-only. Actual right-click command construction passes offline; live UI acceptance remains required. |
| Medium | Both private 64-phase banks include a settled ready-pose/cloth tail. Previous cycle clocks waited through it. | Contact sheet of the entire action and all eight facings at phase 0 / active endpoint / old final endpoint; high confidence in tail content. Does not establish every reported live gap's cause. | Cut plays phases 0–47, thrust 0–55; retain windup/contact/recovery at prior rate. Native sustained-cycle fixture passes. Author must review visual joins/cloth and live target retention. |
| Medium | 85% scale undershoots the author's preferred size. | Author's explicit revised requirement. | Change cached geometry clone factor to .95. All world routes/pivots/materials covered by production managed checks; live size review remains required. |

The new selection hook is guarded by the pinned native DLL, exact code hash
`04b2b2dbf84f110966d43e1bc63ed84e86ff933311a3a4b845710ae4969d062d`,
and live entry-byte conflict checks before mutating the existing Healer hook.
It reads native selected flag `unit+30`, player `+92`, unavailable flag `+29C`,
alive state and exact owner identity/global ID. It leaves all selection counts,
carrier IDs and global unit tables intact. Bounds reject invalid manager count
or player. Native return values other than Healer-only are preserved. Exceptions
fail closed. Detach restores both native entries; callbacks are rooted if detach
fails. Existing per-unit melee flag restoration remains unchanged.

Production path: plugin Awake -> library capture -> persistent driver -> actual
owner identity readiness -> unchanged atlas loader -> pinned native hooks ->
native enemy cursor / order construction -> native common acquisition -> exact
unit Swordsman FSM -> native full recovery/end routine -> next action -> private
visual clock -> .95 geometry clone -> bounded final-camera observation. Healing
carrier state redirects and native death routes remain as before.

Cut's active cycle is 108 native beats, thrust's 64. The source sampling clock
is still 64 phases per 144/73 beats, preserving 0.1.3's approved active playback
rate. Native variant changes/counter wraps restart the visual clock. Shared
native melee damage is processed independently; this is not a DPS multiplier.
The original 64-phase atlas remains complete and byte-for-byte unchanged.

## Reproduction, tests and observability

`checks/reproduce_chaining.ps1` exports the committed failed 0.1.3 controller
and uses the same current native fixture against baseline and candidate. Baseline
must exit 17 with `EXPECTED_HEALER_ONLY_ORDER_REJECTION` and
`EXPECTED_SETTLED_POSE_GAP`; unexpected failures stop the runner. Candidate must
pass, including actual native enemy cursor, right-down/right-up decision and
AttackUnit command (`4`, target `2`, global `102`) construction/queue submission.
The native console fixture never opens Steam or sends OS/game input.

The full native fixture runs 700 simulation beats with a valid target, actual
fighter FSM and actual combat end routine. It checks repeated complete cycles,
no unrelated idle, exact cycle boundaries and no prolonged final-phase hold.
The shared `182B00` timer arithmetic is simulated; map acquisition queries,
facing/bookkeeping and damage delivery have explicit fixture boundaries. For
the cursor/order check, selection-box drawing, map path reachability, speech
and chore execution are controlled boundaries. Enemy eligibility, visibility,
selection query and order construction execute native code. Native hurt/impact
audio is stubbed because no console audio engine exists. These tests establish
neither live mouse input, actual order execution, damage balance nor audio.

Negative cases cover stock-only Healer, mixed selection, recycled global ID,
death, unavailable control, foreign player, multiplayer and not-ready identity;
foreign query detours and unknown query fingerprints refuse attachment. Native
entry restoration and per-unit melee flag cleanup are checked. The production
startup/art/renderer fixture retains 82 assertions, run both in desktop .NET
and installed game Mono. Original 0.1.0 startup, 0.1.1 serialization and 0.1.2
presentation RED/GREEN gates, dependency checks, session audit and 1024-frame
atlas integrity checks remain installer prerequisites.

New bounded paint samples include variant, native animation counter, target,
delay and cycle-start beat. Selection eligibility emits at most 16 records.
Existing paint/camera tracing keeps its 3000-record / 32-unit caps and optional
`TraceMovement` switch. Camera coverage is unknown if its callback does not run;
matching assigned references do not prove final pixels. Read existing logs after
the author's test; do not automate desktop/game control to obtain a verdict.

## Self-audit and delivery state

Sol reviewed the complete scoped diff for ABI, native hash/range, manager/unit
bounds, identity/owner readiness, native callback forwarding, conflict refusal,
partial attachment cleanup, detach rooting, per-unit restoration, sprite cache
ownership, unchanged masks/pivots and committed-only installation/rollback.
The known native conflicts/identity risks have explicit negative tests; no
unresolved write or detour concern was identified in this pass. This is a
self-audit, not an independent review. Cloth endpoint continuity and live
selection/order execution remain author-facing visual/gameplay checks.

Candidate version: **0.1.4**. Installation state is determined solely by
[installed.json](installed.json); before its update, 0.1.3 remains installed.
The installer backs up that owned folder and receipt, verifies every new owned
hash plus protected-file fingerprints, and refuses a running game. Missing
melee sound I-09/U-ICO-09 remains **OPEN**. No issue is closed on build results.

The first committed-export installation attempt from `ffe27305c4` refused a
CS0136 local-name collision in the strengthened terminal-hold **test fixture**,
before any game files were changed. Rename that local to `activeTerminal` and
rerun the complete installer gates; the production controller is unchanged by
this fixture repair. The rejected install log remains ignored/local.

Author's checks on the corrected installation:

1. Select an Icon Bearer and right-click an enemy. Verify attack cursor, approach
   and actual attack/damage. Test a building separately.
2. Keep him fighting a surviving enemy: successive cuts/thrusts should complete
   recovery and chain without standing pauses. Check several directions. Stop
   must still stop; a lost target may return to idle.
3. Compare the .95 size with nearby troops and confirm the accepted strike speed
   remains. Confirm default walking, stock Healer healing and existing aura.

## Corrected installation record

**INSTALLED 0.1.4** at 2026-10-07T19:56:42.0062469-05:00 from
`470c62bcac08f046f399633dbf2f6fd90bdd4ffb`. Full committed-export gates pass:
82 production managed assertions on desktop .NET and installed Mono, exact
failed-baseline RED/candidate GREEN regressions, actual native enemy cursor/
AttackUnit construction and 700-beat sustained FSM/end cycles, stock/identity/
conflict/detach checks, 10 session audits and 1024-frame integrity. The terminal
active-pose repeat is one beat; eight full cycle boundaries occur in 700 beats.
All seven installed owned hashes verified; 4195 other files and owner DLL
unchanged. Original atlas/provenance hashes match 0.1.3. The complete previous
folder and receipt are verified in `runtime/icon-bearer/backups/20261007-195641-controller`.
New controller SHA-256: `A8AEDB4CA4D4F1A1412E8C9B914804E60CE8F12B4CAC5347E395C95E61691296`.
Current in-game acceptance remains pending the author; no game was launched or
desktop controlled. I-05/I-07/I-10 stay QA/open, I-08 records prior rate approval,
and I-09 audio remains open.
