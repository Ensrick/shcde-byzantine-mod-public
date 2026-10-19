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
## Selected-consumer continuation: source boundary only

The sections above preserve the original baseline. On 2026-10-19 a separate
private correlation successor passed **238 recorded assertions across 56 distinct
labels** in the same guarded record-only adapter family. Both named successors
to the nested failures passed: the unrelated skipped inner attempt preserved the
outer receipt and spent the last round; two eligible nested attempts each spent
once and left one round. The original two RED results were not replayed or erased.

The selected host compiles the actual proposed `OrdnanceRuntime` callbacks and
invocation-key store with eight manual sources and two generated sources, 174
references and ten ancillary compiler inputs. The frozen StartupFixture remains
`33d67649829a2b325715ebd6769c51cb04da07c59a63f7fc3f60d8393c4339da`;
the SE577, Units `ee793d47`, SDK `ed3b4af6` and CoreLib guards above are unchanged.
The notifications are **local immutable DTOs modeling the proposed source2
contract**. The typed producer subscription is excluded; the runtime constructor,
subscription and UI are unentered boundaries, with explicit refusing stubs.
This is selected-source consumer evidence, not a full original-project/API build
or proof of actual producer-to-consumer delivery.

The host build returned 0 with zero warnings/errors. Its collector then failed
on six unlisted XML/PDB sidecars, before running any test. Those six emitted files
match their installed originals in a later readback; they were **first observed
after the build**, not initially held across it. That collector and the earlier
FileNotFound collector remain failed records. The continuation reused the existing
DLL once, with no restore or rebuild. Its compiler-out/bin identities are:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Checks.dll | 97,792 | `7e4b8e96b3f6dc817c97f222ff870f62cf02aea8284b006357425978c8e69f70` |
| Checks.pdb | 28,936 | `fa2c29ad657ca61709261468fbaec6133500c6b18c28d2268b474520412ce426` |

The one selected-mode run returned 0. Checks include duplicate terminal delivery,
final source/owner/type changes, raw Original results independent of mutable Post,
modeled Post failure, failed/skipped/invalidated completion cleanup, epoch changes
including terminal-only new epochs, nested Pre publication order, local reset,
disabled/disposed cleanup, recycled identities, ordinary units, held/empty guards
and invalid projectile records. The 238 count includes repeated setup/identity
assertions; it is not 238 independent gameplay scenarios.

The closed continuation took 5.2691 seconds, reached owned Job active0 and passed
its strict final output census. All 682 outer read holds and 258 nested run holds
kept their recorded identities/hash bookends. Outer and inner handle audits
recorded 684 and 259 integer-one closes respectively. All 58 emitted artifacts
and the six original sidecars were held for this continuation. These are separate
lease domains and containment observations, not game performance measurements.

The correction remains private and uninstalled. Full typed bridge/API integration,
native projectile lifetime/order/coexistence, genuine Depot arrival/payment,
hold/post-return/AI behavior, visible kits and author acceptance remain open.
No production source was admitted and ammunition was not activated. V-02, V-05,
P-09, P-10, S-DEPOT and U-VAN remain open.

| Separate continuation evidence | SHA-256 |
| --- | --- |
| CLOSED_ONE_RUN_READBACK.json | `ef9c47b44b54705e3ff137495594aa8fe2a95adfff956187cd90a8405bb4ac62` |
| ACTUAL_CSC_CLOSED_READBACK.json | `f6e5083f952b440cba19e08fa79e0a66f1e15922b70de8250cb7b03275b0a074` |
| Continuation EXECUTION.json | `de5a99784a36dc8fd52fe8d9ba9993c8a3dabe78bbf2c99fd173289d7a598c2a` |
| CORRELATION_RESULT.json | `2108a4d28b97a9cf561fd36ddcd91fd85932c805fdb7e215ed00d953cc91ef93` |
## Full typed production compilation: separate qualification

The actual eight-source Ordnance production library now compiles against the
full original-project SDK proposal DLL. Root ran the five contained MSBuild
phases once: prepare, preprocess, discovery, qualified capture and one Compile.
All five exited 0. The private net481 project derivative changed only the exact
Compile list and SHCDESE HintPath; original properties and the other eight direct
references remained unchanged. The build includes the real Runtime, key store,
typed `ProjectileInvocationSubscription`, plugin and UI. It contains no selected
host Program, constructor refusal stubs or copied producer API implementation.

Actual compiler capture recorded 53 arguments, eight manual plus two generated
C# files, 20 references, one generated editor configuration and 117 active
imports. All nine direct references matched their exact physical tuples,
including proposed SE `3392f695` and unchanged installed ByzantineSdk `ed3b4af6`
and R3 `8d77d5e9`. No analyzer or embedded resource was present. The compiler
emitted zero diagnostics under its actual unchanged SDK defaults:
`/warnaserror+` and `/nowarn:1701,1702,1701,1702`. No new suppression or version
normalization was introduced. This establishes compilation under those defaults,
not universal version or runtime compatibility with the private SDK proposal.

| Genuine compiler artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| ByzantineOrdnance.dll | 42,496 | `b010518795b8ef10ff3ac8ec5b30439d70d232b9f9bb8511daf86724df9cc008` |
| ByzantineOrdnance.pdb | 12,384 | `585a1cb036c31945487fb46e8c01dd2a017bfadef5554da89058fc8477662e7c` |

The actual `/out` operand matches that DLL; only its DLL/PDB pair was emitted,
with no dependency or config copy. Discovery, capture and build sidecars were
raw-identical; evaluated items/properties matched except observational
`AccessedTime`. The 3,778 control inputs and 3,792 captured owner inputs retained
their recorded bookends. All 7,570 file closes and ten phase Job/process closes
returned typed integer 1; all five Jobs reached active 0. Strict output census
passed. The final owned 63 files occupied 14,779,228 logical / 5,937,418 allocated
bytes including the result receipt, below 64 MiB. These are build containment
observations, not gameplay performance measurements.

The exact production result is
`7a21084e2c9ab9574da7d1281031b7b28f3771e03ed7cd7051a29e9579f0e7ce`;
its separate DATA readback is
`05e397eb00d6a60d19e61b217b4615c9b5457cedaf99f90829de26f61c05ade5`.
The SDK producer is bound to actual source3 result `9365f317` and DLL
`3392f6957f32e5b7881e1de3a538728a210087468fd15f7f9bbff9a9cd5b0d43`.
Those private records are preserved under the existing ignored work area; this
paragraph summarizes them rather than creating another execution record.

This closes the full production **typed API compilation** gate only. The earlier
238 assertions retain their modeled-notification boundary and were not rerun or
credited as real subscription delivery. The new DLL was not loaded or invoked.
Actual emitted initializer/R3 safety, subscription delivery/disposal, runtime
binding, constructor/lifecycle, native identity/order/coexistence and all
Depot/hold/return/AI/visible-kit behavior remain separate gates. No production
source/runtime admission, private SDK installation, ammunition activation,
release or author acceptance follows. All listed issues remain open.

## Actual managed typed delivery: separate qualification

A subsequent private host loaded genuine producer DLL `3392f695`, installed
R3 `8d77d5e9` and the complete production Ordnance library `b0105187`. It directly
called the producer's managed notification methods and registered the real
compiled `ProjectileInvocationSubscription`; no copied producer API or bridge
implementation was used. It passed **68 assertions in 10 groups, recording 28
callbacks**. Those counts are separate from the earlier 238 selected-consumer
assertions.

Callbacks preserve signed player/source boundaries, the projectile type,
long IDs/results, generation and completion flags. Two registrations each
received one copy of every applicable notification. Nested publication inside
subscriber B produced outer Start, inner Start, inner Complete, outer Complete
for both registrations. A partial attempt emitted only completion; reset rejected
a stale start and marked completion invalidated. Disposal silenced both
subscriptions, and re-registration delivered once to the new subscriber. No
callback or escaping-notification error was recorded.

Lifecycle flags, outcomes and results were **supplied by the host**. This proves
delivery and copying, not native `Original` execution or correct flags from the
detour wrapper. The plugin and `OrdnanceRuntime` constructor, actual runtime
callback, ledger and supply actions were not entered. The producer retained its
ordinary private identity 1.0.0.0; R3 was 1.3.1.0 and the consumer 0.1.0.0. This
does not qualify an official SDK release or full plugin dependency activation.

Root ran one BCL-only host build and one execution, both raw 0. Capture contains
one manual and two generated sources, 164 framework references and 10 ancillary
inputs. Nine ancillary hashes came from capture; the remaining SDK global
configuration was separately initially held. The compiler `/out` DLL matches
the invoked bin DLL (`aa20f464b2b687dc624720dbed92f7c707f779da07ff07fa76c605147d63ce1e`,
49,664 bytes). No production library was rebuilt. The declared 230 inputs plus
five dispatch/control files retained their recorded bookends. All 237 outer and
188 inner typed handle closes returned integer 1 in separate lease domains. The
outer Job reached active 0, cleanup was empty and strict census passed. The
contained result closed in 5.6761 seconds; this is not game performance or a
whole-SDK/OS closure claim.

HP2 remains failed: its duplicate `System.Private.CoreLib` TPA-path key stopped
before any target module loaded (`targetModules=[]`, no events). HP3 added only
73 host-source bytes to normalize and deduplicate identical runtime paths; strict
identity/path and unmanaged-load guards, project flags and runner code remained.
This successful result does not relabel HP2 as a passing delivery run.

Actual EXECUTION is `7ee049ed2d43bf9ec1fe55a9860b456782f8701fa9cc4eae9b8d2932568d0930`; HOST_RESULT is `8c8b20821f8a7a0c1c87fab414c40d1c8e82f4a9a75eb9c48836e210dc991583` and the separate DATA
readback is `e440f14347c9f381552f7c3a002af6184b8b0fff643bcca57a5f64fd4641e428`. These original private records remain preserved; this
is a portable summary.

This advances real managed subscription delivery only. Native wrapper mutation,
skip, exceptions/restoration, projectile identity/order/coexistence, full Runtime
and ledger integration, Depot arrival/payment, hold/return/save/load/AI and
visible kits remain open. No native supply correctness, activation, installation,
production source admission, release or author acceptance follows. All listed
issues remain open.
