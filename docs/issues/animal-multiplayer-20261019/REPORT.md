# FWP-U-36a: current-world authority and animal table restoration

State: multiplayer/restoration correction blocked after offline investigation.
No permission adapter, dependency replacement or runtime change is admitted.
The separate polling correction is committed in the landscape companion as
`04e99a7d3b60bac6282c39064a86347ac5be7802`; its controlled checks do not qualify
multiplayer behavior.

Historical runs on SE 2.14.2/`577f9aab` refused Animals 0.2.3 R5 before
constructing its runtime. The current installation is official SE 2.14.3,
SHA-256 `5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498`.
Animals R5 remains unchanged (`aa2b3cdb`, source `abfb7d063`) and still refuses
before runtime construction. Its dormant tick path therefore cannot explain
current startup or per-action stalls. Reactivation must resolve the defects below first.

The native game-mode value is insufficient authority: both solo skirmish and
real multiplayer use mode 3. The skirmish mode identifies game rules rather
than whether the session has network peers. Managed load/stop control flow also
does not establish that native mode values describe a successfully loaded,
current world. The public multiplayer API requires the main thread and returns
false when its director is absent. The projectile callback is synchronous on
its caller, whose thread is not qualified. Neither a cached singleplayer flag
nor a direct call from that callback is a justified replacement.

A second defect survives a per-callback multiplayer guard: global Hyena HP and
melee changes can outlive their world. Actual SE unload code calls
`ClearOverrides`, but R5 uses RedBird `SetValue`. Executing the real dependency
on an owned 16-byte buffer produced:

| Operation | HP | Melee |
|---|---:|---:|
| Original | 12000 | 1000 |
| SetValue | 5000 | 500 |
| ClearOverrides | 5000 | 500 |
| ResetToOriginal | 12000 | 1000 |

Both unselected slots stayed unchanged and the allocation was freed. This is
real dependency behavior on constructed memory, not execution against the game
or proof of native map-initializer ordering. RedBird.Core SHA-256 is
`ee4b036c486077f7d8898ae054f124edde73e6ae1a059e8991c361e2b720d29f`.

Blind reset or Push/Pop is also insufficient around legitimate other table
writers. Seven actual dependency counterexamples include removing a foreign
top entry, leaving a disposed value buried below it, and same-value replacement
that cannot be distinguished by reading the value. A private token-coordinator
prototype passes 21 controlled cooperating-writer checks but cannot enforce
ownership over direct writers. It remains private and is not a production fix.

Further work requires a positive current-world/network authority contract and
an enforceable table-writer ownership/restoration contract. The next bounded
passive observation should join native mode, main-thread-confirmed network
state and load/stop epochs across solo, multiplayer, load failure and teardown.
At the time of that investigation, game observations were held while the author
tested another game. No unsafe permission fallback has been installed; the
current activation blockers are the authority and restoration contracts above.

Raw hashes, actual IL readbacks and controlled probes are retained under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/animals-mp-scan/native-safe-api-audit-1/`.
The closeout is `OFFLINE_BLOCKED_CLOSEOUT.json`, SHA-256
`77005172336b04ca7e04dca05b22af3c6264501774861a8d60868881a66ab96c`.
The local-buffer result is `ACTUAL_REDBIRD_LOCAL_OVERRIDE_LIFECYCLE.json`,
SHA-256 `b4650d670a65fdd27be905aa04853b597bc3f2aecd5c62a9738758af1fdefc4f`.
No whole-issue or author acceptance is claimed.
## Historical refusal and source-only followup, 2026-10-21

The preserved S2 run `byz-20261020-194719-5fb814` reports
`ANIMALS_REFUSED unreviewed SE binary`. Readback matched all seventeen files
of the installed R5 receipt, source `abfb7d063`, DLL `aa2b3cdb`. Its shared R3
guard accepts only SE2.14.1/`b170f163`; the then-installed2.14.2/`577f9aab`
failed both version and hash. Then-staged2.14.3/`5cb1c33b` was also excluded.
Official2.14.3/`5cb1c33b` is now installed, and unchanged R5 continues to refuse
it before runtime construction, hooks or stat writes. This does not explain
current startup stalls. The historical run and its raw FAIL remain unchanged.

The historical main18 candidate contained no Animals replacement. A pin-only
update remains unsafe. Source followup establishes that the requested health
effect need not mutate global tables: public per-unit health setters exist and
R5 already reconciles individual health. There is no established equivalent
per-unit melee setter. The existing humanoid per-hit damage implementation
excludes animals and depends on humanoid AI state; copying it would also lose
exact-victim defence composition after the first positive Pre.Damage writer.
An animal per-hit alternative therefore needs genuine producer coverage and
damage-composition qualification, rather than assumed equivalence.

Positive callback-safe current-world/single-player authority, including solo
skirmish, remains missing. Stat handling requires either enforceable global
ownership/restoration or a qualified per-instance/per-hit replacement. The
source pass found no safely activatable correction and stopped. Native fallback,
art, configuration and production installation are unchanged. Earlier testing
holds above are historical; the current blocker is these exact contracts, not
permission to repeat a launch of the same refused binary.

Local source-only evidence is in
`_work/startup-resume-20261020-1/animals-se-compat-source-proposal-1/`:
`REPORT.md` SHA256 `9d1977febd3e2f81648a348e16b02517e57c3556ec29e0948905f6c2d809ea32`
and `FOLLOWUP_DELTA.md` SHA256
`f95c4fc8a7336265a78a34c7e89b86c710904fd9785f65d6d14b33382fd87a25`.
No implementation, SDK/build/test/native/game execution or issue closure follows.

