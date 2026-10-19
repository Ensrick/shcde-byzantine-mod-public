# Vanguard/Depot callback baseline — 2026-10-19

The actual `OrdnanceRuntime.OnProjectile` callback loses an outer shot capture in
two constructed nested sequences for the same source unit. Both failures were
reproduced against the original production project. The callback test exited **1**
with `BASELINE_SOURCE_RED`; this records a source-contract failure, not a fixed
consumer or a native/game reproduction. V-02, V-05, P-10, S-DEPOT and U-VAN remain
open.

## What ran

The owner was built from frozen commit
`1bd06da499918c6472e5a33479f995710f1fd7e2`, using its original
[project](../../../runtime/ordnance-depot/ByzantineOrdnance.csproj) and six unchanged
production sources. Actual compiler capture recorded eight sources including two
SDK-generated files, and 123 references. The existing
[fire-checks project](../../../runtime/ordnance-depot/fire-checks/Checks.csproj)
compiled the two optional diagnostic fixture changes: five manual sources plus
two generated files, and 173 references.

Nine direct commands ran once: two restores, two genuine builds, four replays by
the existing saved-binlog reader, and the callback diagnostic. Their raw exits
were `0,0,0,0,0,0,0,0,1`. These are direct command counts; compiler and other owned
Job descendants are not counted as nine OS processes. No prior suite was replayed.
The two actual Csc object outputs matched the reported/invoked bin DLLs by hash
and length:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| ByzantineOrdnance.dll | 39,424 | `aaf489b6f820d42a4489b382e22a0a249927d7cf0f4ac25996e91254bb6be5a6` |
| Checks.dll | 66,560 | `cff59d83c53e146c3711db0895e9f01dcdf2784c7d9f5ffa2567e9bde4d93536` |

The diagnostic used installed SE bytes
`577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175`,
Units `ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7`
and SDK `ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0`.
The record-only fixture requires the qualified .NET 9.0.13 CoreLib bytes. It uses
the real SDK lock, only two controlled manager factories and bounded,
non-executable unit/projectile records. It restores the previous roots and all
manager Lazy fields before freeing records. It bypasses ordinary startup,
private native hooks and the default fixture disposal path.

All 28 recorded positive assertions passed, including exact Vanguard
identity/global/owner sensitivity and a single real callback pair spending
three rounds down to two. Direct nested callback results were:

| Constructed sequence | Initial rounds | Required remaining | Observed remaining | Observed receipt |
| --- | ---: | ---: | ---: | --- |
| Outer lance Pre; same-source unrelated, skipped Pre without inner Post; confirmed outer Post | 1 | 0 | 1 | Outer projectile 5001 absent |
| Two same-source lance Pre calls; confirmed inner Post then outer Post | 3 | 1 | 2 | Inner 5001 present; outer 5002 absent |

Both ended with zero pending captures and the exact predicted source signatures.
The actual callback keeps one `beforeShot` entry per source slot; the unrelated
Pre removes it, while a second eligible Pre replaces it and the inner Post
consumes it. The fixture supplied positive projectile records; it did not invoke
the native spawn wrapper or prove these sequences occur in play.

The contained run closed in 65.1436 seconds with zero owned active processes.
All 6,871 outer typed handle closes returned integer 1; peak owned Job commit
was 143,740,928 bytes. Declared original inputs, compiler/import evidence and the
late-held emitted payload passed their recorded bookends. This is diagnostic
containment evidence, not game loading, memory or frame-time improvement.

## Coverage kept separate

The [existing Arsenal verification record](../../../runtime/ordnance-depot/README.md)
retains its 151 core assertions and historical 28 mapped-native surrogate
scenarios. Those credits are separate from the 28 positive assertions above;
they were not rerun or counted twice. Their substituted supply callbacks do not
prove the full production adapter lifecycle.

The optional mode is in
[Program.cs](../../../runtime/ordnance-depot/fire-checks/Program.cs) and
[StartupFixture.cs](../../../runtime/units/fire-startup-check/StartupFixture.cs).
Its invocation shape is:

```text
dotnet <Checks.dll> --ordnance-projectile-baseline <Units.dll> <ByzantineOrdnance.dll> <game-folder> <receipt.json>
```

The recorded run used the frozen, contained nine-command plan; the command shape
alone does not reproduce its compiler, input-lock or resource qualification.
Exact source RED returns 1; infrastructure/cleanup failures return 2. A different
failure or a no-reproduction result must retain its own state, never be forced
into this result or labeled consumer GREEN.

## Gates before a consumer correction can pass

1. Qualify a producer-owned immutable invocation identity and final arguments
   after all Pre subscribers and the skip decision. Its trusted current-Original
   scope must restore in `finally`; skipped, thrown and nested attempts need an
   unambiguous terminal contract. The installed legacy event pair does not supply
   that lifetime/correlation guarantee. A dictionary-to-stack guess is insufficient.
2. Prove the actual producer's delivery, skip, mutation, nesting, exceptions and
   restoration behavior. Then change the actual consumer to use that contract and
   obtain source RED/GREEN in this same adapter family, with exact identity/global,
   owner, empty/held and error controls. No corrected consumer has run here.
3. Separately establish native projectile records/order/coexistence and the full
   spawn/release/hold/save/load lifecycle. Genuine Depot arrival, paid refill,
   return to the saved wall/tower post, AI supply and 0/1/2/3 visible kit wiring
   remain unverified. Native and author acceptance are required before activation
   or closure; this diagnostic did not install or enable ammunition.

## Preserved evidence identities

This portable report summarizes the original local execution; it is not a new
execution record or a bundle of its machine-specific logs.

| Original record | SHA-256 |
| --- | --- |
| BASELINE_CLOSED_READBACK.json | `384d05125f7769350968b5441f77c0413b524ad54da8c060285fd7b31863b975` |
| ROOT_VANGUARD_BASELINE_INTAKE.json, including both Csc-out/bin joins | `1f4c76ef1b87da0971bf4cbdacf328ed94f645d2f6c91dd5ccdcbfaddbb76bb4` |
| callback-result.json | `a60edad507e53cbad73cf6d00ed7066021a13035f2f5a74e162f96f67adb593c` |
| EXECUTION.json | `b29a672e7d9fa7b3fd581317b3f45533639778df2d3c2e26964923d0f6862bfb` |
