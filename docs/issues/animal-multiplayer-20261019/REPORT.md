# FWP-U-36a: current-world authority and animal table restoration

State: multiplayer/restoration correction blocked after offline investigation.
No permission adapter, dependency replacement or runtime change is admitted.
The separate polling correction is committed in the landscape companion as
`04e99a7d3b60bac6282c39064a86347ac5be7802`; its controlled checks do not qualify
multiplayer behavior.

The installed Animals 0.2.3 R5 refuses the installed SE 2.14.2 before constructing
its runtime. Its dormant tick path therefore cannot explain current startup
or per-action stalls. Reactivation must resolve the defects below first.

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
Game observations are held while the author tests another game. No unsafe
permission fallback is installed to get around that limit.

Raw hashes, actual IL readbacks and controlled probes are retained under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/animals-mp-scan/native-safe-api-audit-1/`.
The closeout is `OFFLINE_BLOCKED_CLOSEOUT.json`, SHA-256
`77005172336b04ca7e04dca05b22af3c6264501774861a8d60868881a66ab96c`.
The local-buffer result is `ACTUAL_REDBIRD_LOCAL_OVERRIDE_LIFECYCLE.json`,
SHA-256 `b4650d670a65fdd27be905aa04853b597bc3f2aecd5c62a9738758af1fdefc4f`.
No whole-issue or author acceptance is claimed.
