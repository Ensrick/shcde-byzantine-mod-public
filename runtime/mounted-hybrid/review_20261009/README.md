# Attack-order correction candidate0.1.1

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

## Release blockers for the next reviewer

1. Audit native callback ABI/relay lifetime, partial-initialization cleanup,
   threading and coexistence against actual installed SE/Units. This document
   is a self-audit, not the required second technical review.
2. Exercise or resolve real navigation/path completion/contact at walls,
   gates, blocked/crowded routes and moving targets. These are not certified by
   a path-builder double. Verify repeated identical high-level orders and real
   map/save lifecycle. Do not label a moving state as a completed lance attack.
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
