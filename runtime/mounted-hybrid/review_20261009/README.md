# Attack-order correction candidate 0.1.2

Current state: **INSTALLED for bounded author QA, not accepted**. Exact source
1dda34a43fc9f5353eb47f3d81c4c194d59290c3 passed the independent final review and
committed build. [Review verdict](independent-review-0.1.2.md) and
[installation/rollback](../INSTALLED.md). Historical uninstalled states below
describe their respective checkpoints.

## Current 0.1.2 correction

Independent read-only reviewer: Codex agent `mounted_native_review`, authorized
by the author. The final verdict permits bounded author-QA staging only. The reviewer
reproduced an actual callback queued on the engine lock before disposal:
old0.1.1 nulled `update`, swallowed its later null-reference fault and failed to
forward the native update. The repository regression independently reproduces
this on unchanged commit75c11513; see `prepare_lifetime_red.py` and
`queued-callback-RED.txt`.

0.1.2 publishes and detaches under the same lock. Its handle is owned before
manual hook activation. Caller patches restore before the outer update hook;
the entry is checked against our published bytes before restoration. A late
callback forwards once to the restored native entry after detach. It never
calls the freed trampoline. On refused detach it retains the still-owned
trampoline and all callback roots. Query/shot forwarding delegates are not
nulled. Retired targets remain rooted for process lifetime; this intentional
retention avoids claiming the lock retracts already-entered callbacks.

The installed managed PolyHook wrapper clears its trampoline during `UnHook`.
[Upstream native unHook](https://github.com/stevemk14ebr/PolyHook_2_0/blob/master/sources/ADetour.cpp)
also frees it; retaining only a copied trampoline pointer is not an acceptable
fix. The fixture uses the actual installed backend and restored native function.

The development run passes 100 checks. In addition to queued entry, original
output equivalence and exact late forwarding, it rejects an unknown interior
controller owner before any write. The old 0.1.1 accepted that owner in the
reviewer's isolated RED probe. The new guard compares the complete live 4427-byte
body with its pinned canonical bytes; shared query/shoot entry owners outside
that body remain supported.

The reviewer traced the common native contact check at RVA195170, called before
the carrier FSM. It publishes victim/global identity, then enters state106 at
a movement boundary or sets the pending contact word for the next boundary.
The integrated console probe executes that actual function, the pending edge
and native path-completion at RVA188340. It does not invent a state106 write in
the production controller. Fixture units are positioned manually; named planner
hosting and path construction/traversal remain doubles. Full navigation on a
real map, full Fire Siphoner behavior, damage, audio and author acceptance remain
unverified. Native contact observation is diagnostic, not a damage assertion.

The correction also prevents recycled slot generations accumulating in the
engagement save and rejects duplicate source IDs on load. Callback cleanup
restores the prior nested scope inside the engine lock. Configuration defaults
enabled for the guarded author trial and respects existing Enabled=false.
Committed rebuild passed 100 checks with zero build warnings/errors and zero
candidate ABI warnings/errors. Independent retained queued/interior/contact
probes passed 86/91/90 checks against byte-identical committed production source.
The guarded installation added only the companion DLL/info; all other plugin
and config files remained unchanged. Author acceptance is pending.

## Historical 0.1.1 evidence

Owner: Sol. Self-audit only. Uninstalled, disabled by default; author acceptance
pending. Root failure: the R138 installed package had no melee-first controller.
The separate old0.1.0 prototype also collided with Fire Siphoner's shared native
target-search entry. Installed game/plugin/config files remain unchanged.

## Complete correction under review

Explicit reachable unit/building attack commits to mounted pursuit immediately
and suppresses bow acquisition/shooting for the exact saved Border Rider. An
inaccessible wall target retains native bow behavior. Automatic engagements still
require defensive/aggressive stance, with saved return destination and leashes.
No manual weapon toggle, swap animation, new strike or damage/audio dispatch.

The candidate intercepts eight audited five-byte CALL instructions inside the
Horse Archer FSM: four query and four shot calls. Native query/shoot entries
remain owned by existing plugins/SE. Relays tail-jump to rooted Win64 delegates,
keeping the original call stack and shadow space. The complete4427-byte controller
is pinned to SHA256`569b2e3458fcb4e77e204427284623f84c13cc04ec6a8318886d1383b0d287af`;
Iced verifies all eight instruction boundaries and destinations. Every patch
must replace exactly five bytes. All live sites are checked before any write.

Movement uses SE's named `c_game_unit_issueorder_movehere_hook_impl`, including
its existing observers. A positive result alone cannot authorize movement:
unchanged Pre/Post request, current source/global/order, chosen destination and
native path evidence are required. Skipped/redirected requests, recycled units
and replacement orders cannot receive the stale state/bow writes. Buildings keep
the engine's already chosen legal contact point. Signed elevation offset is
preserved. Runtime/offline metadata guards bind every accessed unit field.

## Regression evidence

The old production `Install` fails at RVA18E9A0 with an existing entry owner.
The preserved RED log is in this folder. The corrected startup reaches the native
decision on the same pinned DLL with a real installed RedBird entry detour in
place. This is not execution of the complete Fire Siphoner plugin.

Candidate82-check coverage includes:

- Real Horse Archer FSM, native enemy eligibility and PCL graph queries.
- Reachable explicit attack, bow interruption, wall bow fallback, building
  contact, defensive acquisition, hold-ground refusal and saved return order.
- Stock carrier native output before/after detachment, forwarded shared query
  exactly once, existing query bytes preserved through installation/disposal.
- Wrong/recycled identities, multiplayer, unknown hook/caller owner refusal,
  third-patch failure rollback of the complete function, save corruption.
- Named-planner skipped-positive result, redirection, source recycling, order
  replacement, missing planner capability and positive result without a path.
- Actual installed SE field metadata, production Awake/readiness/save/teardown.

Explicit test boundaries: Unity/BepInEx/save host, tribe API, mutable SE planner
event host and the native path builder/idle/completion/tribe housekeeping. Native
shot is a counting sentinel, not real projectiles or audio. The prior RedBird
entry callback forwards; it does not implement Fire Siphoner identity/gameplay.
No game process, desktop input or game file write occurs in these checks.

## Promotion and author-QA gates

1. Audit native callback ABI/relay lifetime, partial-initialization cleanup,
   threading and coexistence against actual installed SE/Units. This document
   is a self-audit, not the required second technical review.
2. The actual contact/completion probes resolve the missing native continuation
   for a bounded author-QA trial. Real navigation at walls, gates, blocked or
   crowded routes, moving targets, repeated high-level orders and map/save
   lifecycle require author QA after controlled installation. They are not
   certified by a path-builder double. A moving state is not a lance strike.
3. Gate installation from the committed source on fresh dependency currency,
   complete installed ABI/native composition, closed-game lock, exact payload,
   protected hashes and rollback. Never rebuild the shared dirty Preview/Units
   just to deploy this companion.
4. The R138 duplicate-layer art, back spear and complete coat/shield variants are
   separate required open issues. Installing this controller would not fix them.

Read author game verdicts separately from offline results. Do not mark U-BOR-05
or the complete Border Rider accepted until the corrected installation passes
the author's distinct pursuit, wall shooting, automatic stance, cancellation,
stock-carrier, save/load and contact-combat checks.
