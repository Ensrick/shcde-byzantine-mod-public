# Changed Mono body-preflight regressions

These readable cases are source only until a bounded qualification receipt says
otherwise. They use the production entry/comparer. They never invoke a selected
DDS/Unity target or construct/apply a Hook. Keep the ordinary GuardTests project
free of Unity/Hook dependencies; reuse the existing bounded offline host pipeline
for these metadata-specific cases, with generated projects and outputs ignored.

`OWNER_FIXTURES.md` describes the entry, owner/config/diagnostic boundary cases.
`UnitySerializedBodyCases.cs` provides 24 changed-body assertions. Its separate
host links the actual `runtime/selftest/src/DdsFactoryLoadedBodies.cs`; the owner
host's comparer sentinel must not be linked into that host. See
`SERIALIZED_BODIES.md` for the exact comparer boundaries and expected refusals.

## Parameterized model recipe

Supply explicit paths to these exact inputs. Verify byte length and SHA256 before
reading, retain the parsed buffers/source pins, and verify the files again at
closure. Unknown versions refuse; never silently repin.

| Input | Bytes | SHA256 |
|---|---:|---|
| UnityEngine.CoreModule.dll | 1275640 | `e468e19789d608b41e2c7fe4f367c7082fece7d1883f568e75870f6c5384cc86` |
| BepInEx.Preloader.dll | 43008 | `55d3895351a9d16b63b6f35f1c01b44ac650979e853d0bd3a442b92a082af64f` |
| BepInEx.dll | 128512 | `8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70` |
| Mono.Cecil.dll (0.10.4.0) | 339456 | `7ae470288fff4a402899c254d0a76cefef55877f5c54f96e83c797cc5bb6e2f6` |
| Installed Managed/mscorlib.dll | 4631552 | `066a409f9228c9478d506d769978f0065fa42f9ccc97bfa266ee4451f4cbafad` |

In one bounded child, load only the Cecil tool into the CLR. Read the other four
PEs through Cecil metadata; do not CLR-load or invoke their methods. Add only the
explicit input Managed/BepInEx-core directories to Cecil's resolver, and reject
any resolved input outside the admitted pin set. The qualified model resolves
only the admitted mscorlib. Perform this fixed reconstruction of installed
`Preloader.PatchEntrypoint` MethodDef `06000024`:

1. Require original `UnityEngine.Application` TypeDef `020000e5`, no static
   constructor and no assembly reference whose name contains `BepInEx`.
2. From the pinned BepInEx metadata require the unique `Chainloader.Initialize`
   and `Start` definitions. Import those two references, in that order.
3. Import `System.Void` from the pinned installed mscorlib (identity 4.0.0.0,
   MVID `34c8028f-8a39-4634-9d8f-0d77e409a1ae`). Append Application `.cctor`
   with method attributes 6289 and a single `ret`.
4. From the pinned Preloader metadata import the unique
   `PreloaderConsoleListener.LogEvents` getter. Insert, before that `ret`,
   `ldnull`, `ldc.i4.0`, call getter, call Initialize, call Start, in that order.
   Use metadata imports, not target invocation or a host's reflected substitute.
5. Call Cecil `AssemblyDefinition.Write(Stream)` once. Keep one owned output
   below 2 MiB, with CreateNew file semantics. The frozen model is 1267200 bytes,
   SHA256 `b5d8296596b76bd221943b682acbb397a2e1e7e6fb5e72e1eb00cb802de8bc69`.
   Preserve and stop on a different result; do not retry or install it.

The source MVID `806021f9-55ec-43bb-97cd-1adca41e00da` and COFF timestamp
2147726515 survive. The new `.cctor` token is `06000438`. The two selected
runtime tuples are:

| Method | Token | IL bytes | Raw IL SHA256 | Local signature |
|---|---|---:|---|---|
| LoadRawTextureData(IntPtr,int) | `06001154` | 89 | `73c1797ec81687b1ea11448f0015334182e2b600d388c74a741f38c39606eeb4` | `11000048`, bytes `0703020202` |
| Apply(bool,bool) | `0600115b` | 32 | `cfefac3b7564204db8d12ee4e7a6270e30e5d64b48d75a11067a68b3bbf42167` | `11000004`, bytes `070102` |

Both retain fat-header size12, flags19, maxstack3, initlocals true, Boolean x3/x1
unpinned locals and no EH. All eight changed IL bytes are +1 MethodDef operand
bytes. Canonical tokens `06001153/0600115a` now identify different methods.

For the changed-body host, pin both PE inputs before loading; bind the host and
actual helper's Texture2D type to the rewritten module. Supply the genuine
original metadata methods from a separate module, then call
`UnitySerializedBodyCases.Run(rewrittenPair, originalPair)` in Raw/Apply order.
Require exactly 24 accepted assertions and exit0. Each negative requires its
precise production refusal, not an arbitrary exception. The host must preserve
compiler inputs/references, output caps, creation-time PID/Job closure, copied
environment defaults and first-failure behavior of the maintained bounded owner.
No prior 20/28/33 suites are replayed by these changed cases.

## Limits

This is an offline metadata-import model. Actual Mono ReflectionImporter scope
unification is unobserved; the full loaded image is neither extracted nor hashed.
The runtime entry must still qualify the exact loaded selected bodies and all
eleven signature/IL/header/local/raw-local/EH contracts. Reported Location is a
Harmony-shimmed diagnostic for the single rewritten Core owner, not physical
origin evidence. The other five target owners retain strict path checks.

The original closed evidence is local and ignored:
`mono011-coremodule-loader-audit-1/CLOSED_AUDIT.json`, SHA256
`df6d8c2b6b65221d403294426c21104b86b59a40eadf39db8437fcd9874a66f7`;
serialized metadata `1b2a1a231b4333e5fc219e0a4961ce649c347fa9550b1937eeb7d7abb6aaa781`;
raw contracts `ba3a9692d8d6a4430028a6451b045179fe126e3aa56d22029e5d92aa1fb7a21e`.
The recipe above and committed test sources, rather than those private paths,
define the finite reproduction. Native readiness, Hooks, DDS work and performance
remain separate admissions and are not established by this model.
