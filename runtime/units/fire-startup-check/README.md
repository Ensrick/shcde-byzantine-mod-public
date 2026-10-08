# Offline Fire Siphoner production composition checks

This executable loads the candidate assembly and maintained game dependencies,
maps the independently pinned native DLL into memory in its own process, and
installs the actual SE planner, projectile and fire-spawn wrappers there. It
executes the **candidate's real Flame and Combat constructors**, including real
range hooks, subscriptions and cleanup. It never starts or attaches to the game.

```powershell
dotnet build runtime/units/fire-startup-check/Checks.csproj -c Release -p:GameDir="<maintained game folder>" -p:MSBuildWarningsAsErrors=MSB3277
dotnet runtime/units/fire-startup-check/bin/Release/net9.0/Checks.dll "<candidate DLL>" "<maintained game folder>" "<output JSON>"
```

An optional captured `CrusaderDE.dll` argument can be inserted before the output
JSON. The test host's SE hash must match the game folder; rebuild after changing
dependencies. The candidate version/hash and native/SE version/hash accompany
every receipt. Any failed scenario or unexpected exception exits 1. Promotion
must require `passed: true` and each named required scenario, not a count.

The actual failed 0.1.57 constructor reproduces the `196280` startup exception
with the expected SE hook installed. A corrected candidate must instead install
all seven event routes and the tick driver. Registered projectile events prove
both grenade types are suppressed only for exact live Siphoners, and create a
real combat burst plus a queued visual request. Actual SE projectile wrappers
also prove the native Original is skipped for those shots and called exactly
once for stock carriers. Tests cover dead/reused slots, wrong carriers,
multiplayer, provider readiness, missing or failed visuals, both capacity limits,
all four map reset events, cancellation, disposal and partial subscription failure.

Planner cases execute the actual typed adapter and SE wrapper to check argument
forwarding, full signed 64-bit results, Pre skip/mutation, Post result mutation,
and missing/withdrawn hooks. Actual Range.Acquire tests check path success and
attack-context preservation, including adversarial event subscribers that
redirect or cancel the plan or recycle units. Exclusive range/search patch sites
must still reject unknown modifications. Ignition cases call the candidate's
actual bound ignition delegate through the SE-owned hook, proving its six-int
ABI and Pre/Original/Post forwarding, mutation and skip behavior.

Pursuit authorization proves the final SE result is positive, the observed
request was unchanged and not skipped, both identities and capabilities remain
valid, and the unit currently has a path to the requested tile. It does not prove
path freshness or a new positive native Original result independently of SE
Post semantics. A matching existing path with a positive final Post result can
be accepted. A positive result without a valid requested path must be refused.

## Fixture boundaries

The real production methods are not replaced. The test replaces only the world:
API singleton backing memory, exact unit records, a simple map-row table, the
tick source, and native leaf callees for collision height, planning, projectile
creation and fire creation. The independently verified native hash populates
the production hash cache because the private mapped allocation has no loader
filename; constructor image-byte and live patch-site guards execute normally.

The fixture does not prove game traversal, animated presentation, collision
height fidelity, actual native contact damage or author acceptance. Those remain
separate native and in-game gates. Its purpose is to make the previously missed
startup/event composition regression reproducible against actual release bytes.
