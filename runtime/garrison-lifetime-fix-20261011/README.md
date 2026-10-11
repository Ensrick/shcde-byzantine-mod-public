# Persistent SDK owner — 1.0.0.3 candidate

The author’s failed1.0.0.2 session proves that startup destroys the registered
SDK Unity shell. Its OnDestroy uninstalls mapper hooks; later Garrison clicks
read availability=false in that same assembly. This candidate transfers the
prior instance cleanup to an independent hidden DontDestroyOnLoad owner.

Immediate startup order remains logger, contracts, managed hooks and library
subscription. The owner is established after contracts and before hooks.
Shell destruction records `GARRISON_OWNER shell-destroyed`; owner quit/loss
records `GARRISON_OWNER stopped`. The retained cleanup trace is now
`stage=owner-cleanup`, distinct from actual shell `stage=destroy`.
No availability bypass, cursor force, new detour, native write, asset or sound
change is introduced. Existing API bodies, maps, save handlers and consumers
remain intact. The owner serializes startup/library callbacks with cleanup;
reentrant loss defers cleanup until the current guarded operation exits.

`release.py build --game <game> --source-ref <commit> --baseline <captured SDK>
--out <fresh stage>` exports committed inputs, checks current SE and exact
SDK/BepInEx/game/Unity hashes, runs strict scope and actual CLR regressions,
audits current consumer guards and checks whole-install/native ABI. Only the
bundle’s SDK ships; fixture DLLs are explicitly nondeployable.

`release.py install --game <game> --plan <stage/plan.json> --dry-run` rechecks
source/candidate/consumer/dependency guards. Root coordinates the closed-game
shared lock, final promotion, receipt and rollback through the generic ABI
installer. This task never launches the game or sends input.

Live placement/editor/skirmish and ordinary building behavior remain author
verification. Tests model Unity allocation and native construction/disposal;
they do not establish live Unity survival or real native detachment. Prior
cleanup does not comprehensively deactivate static recruitment/barracks APIs.
Supported SE retains a one-shot loaded library for the process; DLL hot reload
and external unload are unsupported. See [incident](INCIDENT.md).
