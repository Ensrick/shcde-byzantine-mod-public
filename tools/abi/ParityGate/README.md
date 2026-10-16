# tools/abi/ParityGate: static parity gate (G1)

ParityGate checks that two builds of one plugin are the same assembly in behaviour, as far as that
can be shown statically. It gates every step of the source re-baseline
([docs/issues/rebaseline-20261012/PLAN.md](../../../docs/issues/rebaseline-20261012/PLAN.md),
section 2 G1 and section 3 steps 5-21). It compares a from-source build (the candidate) with the
exact installed or intermediate IL-patched DLL it must replace (the baseline). Owner: Claude.

It is offline and read-only: it reads two DLLs and writes one JSON report, plus an optional decompile
diff. It never starts the game and never writes into the game folder.

Version 2 (2026-10-13) answers two adversarial reviews of version 1 (disposition at the end). Allowlists
of version 1 (`paritygate-allowlist/1`) are refused: every entry now names the difference kind, A1
needs declared versions, and A3/A4 are machine-checked.

## Build and run

```powershell
dotnet build tools/abi/ParityGate/ParityGate.csproj -c Release --artifacts-path <work>/paritygate
dotnet <work>/paritygate/bin/ParityGate/release/ParityGate.dll `
  --baseline  <installed or intermediate dll> --baseline-sha256 <64 hex> `
  --candidate <from-source build> `
  --allowlist <plugin>/parity-allowlist.json `
  --refs "<game>/Stronghold Crusader Definitive Edition_Data/Managed" "<game>/BepInEx/core" "<game>/BepInEx/plugins/000shcdese" `
  --out _work/rebaseline-<date>/<plugin>-<layer>.json `
  --decompile-diff _work/rebaseline-<date>/<plugin>-<layer>-decompile
```

`--artifacts-path` keeps `bin/` and `obj/` out of the shared checkout.

| Option | Meaning |
|---|---|
| `--baseline <dll>` | The exact DLL the candidate must equal. Pin it with `--baseline-sha256` or the allowlist's `baselineSha256`. |
| `--candidate <dll>` | The build under test. |
| `--allowlist <json>` | Per-plugin allowlist (format below). Without it, any difference fails. |
| `--refs <dir>...` | Folders used to resolve referenced assemblies, only for decoding custom-attribute arguments (enums). The two DLLs' own folders are always added. |
| `--out <report.json>` | The report. Always written, also on FAIL, REVIEW and ERROR (not for a command-line usage error). |
| `--decompile-diff <dir>` | Also run `ilspycmd -p` on both and write one unified diff per changed type file. The folder must be new or empty; nothing is ever cleaned. Informational only: a failure there is recorded in `decompileDiff.error` and never changes the verdict. |
| `--ilspycmd <exe>` | Explicit ilspycmd. Default: PATH, then `%USERPROFILE%\.dotnet\tools` (ilspycmd 9.1.0.7988 on this machine). |
| `--baseline-sha256`, `--candidate-sha256` | The full SHA-256 (64 hex digits) the input must have, otherwise exit 1. A prefix or an empty value is a usage error. |
| `--keep-nops` | Compare `nop` instructions too. |

Exit code and verdict:

| Exit | Verdict | Meaning |
|---|---|---|
| 0 | PASS | Every difference matched an allowlist entry whose shape the gate verified, or an A3 entry pinned to the exact difference a person reviewed. |
| 2 | FAIL | At least one difference is UNEXPLAINED or CLASS-MISMATCH. |
| 3 | REVIEW | No failure, but an A3 entry covers a difference the machine cannot verify and nobody has pinned. Treat it as not passed. |
| 1 | ERROR | Usage, input or analysis error: invalid allowlist, pin mismatch, allowlist `plugin` not the assembly name. |

Mono.Cecil 0.11.6, the same package and version as `tools/abi/AbiCheck`. Signature encodings and
compiler information are read with System.Reflection.Metadata from the .NET 9 shared framework (no
package).

## What is compared

Every difference must match exactly one allowlist entry (member and kind), or the verdict is FAIL.

1. **Type and member inventory**: types (nested too), methods, fields, properties and events, with
   full signatures, attributes, generic parameters and constraints, parameter names, attributes and
   defaults, constants, field RVA data (by SHA-256), explicit overrides, P/Invoke info, the full
   marshalling descriptor of fields, parameters and returns (SizeConst, ArraySubType, SizeParamIndex,
   SafeArray and custom-marshaler details, not only the native type), and instance-field order for
   every non-auto-layout type. Interface implementations are compared **in metadata order** (it decides
   variant interface dispatch). Types on one side only are reported once, as `type-added` or
   `type-removed`.
2. **Normalized IL per method** (rules below), including exception clauses.
3. **Assembly level**: identity, assembly references (name, version, culture, token), module references
   (P/Invoke DLLs), exported types and type forwarders, module kind, runtime, architecture and flags,
   resources (name and SHA-256), custom attributes at every level **in metadata order** (the order
   `GetCustomAttributes` returns) plus security declarations, the **set of string literals** (`ldstr`),
   and the **signature encoding of every external type**: whether signatures encode it as CLASS or
   VALUETYPE (read from the raw blobs, because Cecil shares one TypeReference per row and hides a
   CLASS-encoded reference once any signature says VALUETYPE; such a reference does not bind at run time).

`<PrivateImplementationDetails>` and injector copies of it (`<ByzantineStartupHash.PrivateImplementationDetails>`)
are one class per side, and their RVA data fields are named by content (`<data 3 sha256=BA7816BF...>`).
The class name is never bound to and the data is reached only by `ldtoken`/`ldsflda`, so the same data
compares equal whichever class carries it; changed data shows as one data field removed and one added.

PE DllCharacteristics differences are a warning only. MVID, timestamps, the debug directory, metadata
row tokens and max stack are never compared. Type, method and auto-layout field order are not compared
(below).

### Member keys

Each difference names one member and one kind. An allowlist entry names both.

| Key | Example |
|---|---|
| `T:` type | `T:ByzantineAudioQuarantine.QuietPageTransition` |
| `M:` method | `M:System.Void ByzantineUnits.VanguardPitchScoop::Drive(System.Int32,SHCDESE.Interop.GameUnit*,ByzantineUnits.VanguardPitchScoop/Scoop,System.Int32)` |
| `F:` / `P:` / `E:` | `F:System.String ByzantineUnits.UnitsPlugin::Version` |
| `A:assembly`, `A:module` | identity, assembly/module attributes, module metadata |
| `A:typeref <type>` | signature encoding of an external type: `A:typeref [mscorlib]System.DateTime` |
| `R:<name>`, `R:module <name>`, `R:exported <type>` | assembly reference, module reference, exported type or forwarder |
| `X:<name>` | resource |
| `S:"<literal>"` | string literal (JSON-escaped, quotes included) |

Kinds: `assembly-identity`, `custom-attribute`, `module-metadata`, `assembly-reference-added|removed|changed`
(likewise `module-reference-*`, `exported-type-*`, `resource-*`), `type-reference-encoding`,
`type-added`, `type-removed`, `type-attributes`, `type-shape`, `method|field|property|event-added|removed`,
`method|field|property|event-metadata`, `method-body`, `string-literal-added`, `string-literal-removed`.

Keys drop the assembly scope of external types for readability; IL operands and `signature:` lines keep it.

### Compiler-generated members

C# names lambdas, display classes, state machines and delegate cache fields with ordinals
(`<Start>b__26_3`). Reordering an unrelated method, or compiling the files in another order, renames
them without any change in behaviour. ParityGate never matches them by name or ordinal:

- Each one is assigned to its **owner method** (from its own name, from the names of its lambdas, or
  from the method that creates it). `<>c` and anonymous types are shared.
- Inside each (declaring type, kind, owner) group, members are paired by **content** (signature plus
  normalized IL with generated names masked); what cannot be paired by content is paired in source
  order, so a changed lambda shows as a body difference of `<Start>b#0`.
- Each pair gets one canonical name on both sides: `<Owner>b#i`, `<Owner>g__Name#i`,
  `<Owner>c__DisplayClass#i`, `<Owner>d#i`, `<>f__AnonymousType#i`, `<>9__<lambda>`; one-sided names
  get `#+k`. Every rename is listed under `generatedRenames`.
- Names without an ordinal are kept: `<>c`, `<P>k__BackingField`. Hoisted-local fields of state machines
  (`<i>5__2`) do carry a slot ordinal, but they are compared by raw name: the same source gives the same
  ordinal, and a different one shows as a difference.

**Generated member names are deliberately not compared.** Anything that binds to one by string (a
Harmony target, an IL recipe, reflection on `<Main>b__1_0`) is not covered: a renumbered lambda PASSes.

## Normalization rules (IL)

Normalized (treated as equal):

- Short and long opcode forms (Mono.Cecil `SimplifyMacros`).
- **Branch targets are labels** (`L0`, `L1`, ...) numbered by the rank of the target among all targets
  of the body (branches, switch tables, exception-clause boundaries), and every target carries its label
  line (`L3:`). An inserted instruction that is not a target changes no other line, so a diff shows only
  the real edit (the L1 `Drive` edit is now 1 line against 5, not 132).
- Locals renumbered by first use; locals the IL never touches are not compared; `.initlocals` only when a
  used local or `localloc` exists.
- `nop` dropped (unless `--keep-nops`); a branch or clause boundary on a `nop` moves to the next instruction.
- Tokens as full names with assembly scope; generated names as canonical names; max stack not compared.

Never normalized: every opcode, constant (floats by bit pattern), string literal, call/field/type/token
target, parameter index, and the exception clauses with their kind, catch type, boundaries and order.
Unreachable code is not removed.

## Allowlist format

`parity-allowlist.json`, committed beside the plugin's csproj:

```json
{
  "schema": "paritygate-allowlist/2",
  "plugin": "ByzantineUnits",
  "baselineSha256": "eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c",
  "versions": [ { "from": "0.1.66", "to": "0.1.67" } ],
  "dependencyVersions": [ { "name": "SHCDESE", "from": "2.12.0.0", "to": "2.14.1.0" } ],
  "notes": "optional free text",
  "entries": [
    { "member": "T:ByzantineUnits.UnitsPlugin", "kind": "custom-attribute", "class": "A1", "reason": "BepInPlugin version 0.1.66 -> 0.1.67" },
    { "member": "M:System.Void ByzantineUnits.VanguardPitchScoop::Drive(System.Int32,SHCDESE.Interop.GameUnit*,ByzantineUnits.VanguardPitchScoop/Scoop,System.Int32)",
      "kind": "method-body", "class": "A6", "reason": "quiet recipe remove-call left the SoundAt argument loads and five pops" }
  ]
}
```

- `plugin` is required and must be the assembly name of **both** inputs (exit 1 otherwise).
- `baselineSha256` (optional) must be the full 64-hex SHA-256; a prefix or empty string is refused.
- `versions` declares the exact version changes A1 may excuse (2 to 4 numeric parts, `from` != `to`).
- `dependencyVersions` (optional) declares, per referenced assembly name, the exact reference version change A7
  may excuse (4 numeric parts, `from` != `to`, one pair per name).
- One entry covers **one difference**: `member` and `kind` exactly as a report prints them. A duplicate
  (member, kind) is an error. There are no wildcards; a `*` that is not part of a pointer type
  (`GameUnit*`) is refused. Unknown properties are refused.
- `class` is A1-A7 and `reason` is required. `reviewedDiffSha256` is allowed on A3 entries only.
- An entry that matches nothing is listed in `unusedAllowlistEntries` and as a warning.

### Classes

Each class is checked by shape. A matched entry whose difference has the wrong shape gives
`CLASS-MISMATCH` (a FAIL), except A3, which gives `NEEDS-REVIEW` (verdict REVIEW, exit 3).

| Class | Covers | What the gate verifies |
|---|---|---|
| A1 | Version changes | Only version carriers may change, and only by a declared `versions` pair: the identity version, `AssemblyVersion/FileVersion/InformationalVersion` (a `+<hex revision>` suffix may change freely; `0.1.66.0` and `0.1.66` are the same version), and the third argument of `[BepInPlugin]`. Every other attribute (BepInDependency minimum versions, TargetFramework, AssemblyMetadata) must be equal. In a method body (`ldstr` lines) or a field constant named by the entry, the baseline with the declared versions substituted as whole tokens (a `v` prefix is allowed) must equal the candidate. A literal entry must contain a declared version and map to a literal on the other side. |
| A2 | `public` -> `internal` on linked helper types | Kind `type-attributes` only; visibility Public -> NotPublic or NestedPublic -> NestedAssembly, all other attributes equal. |
| A3 | Owner expressions at listed sites (AbiMigrate R1/R2 vs source) | Machine-checked: the bodies are equal once a `conv.u1` right after `ldfld uint16 GameUnit::r_ControllableForPlayerId` (R1) or after its `ldc.i4 8; shr[.un]` (R2) is removed and that `shr.un` is written `shr`. Removing the R1 `conv.u1` assumes the owner's high byte is 0 (PLAN.md risk 6). Anything else is NEEDS-REVIEW, unless the entry's `reviewedDiffSha256` equals the difference's `diffSha256` (printed for every method-body difference): then it is ALLOWED, listed under `humanReviewed`, and any later change to that body needs a new review. |
| A4 | W1: the Hoplite StatProfile table | Only when `plugin` and both assemblies are `ByzantineHopliteBalance`, only `M:System.Void ByzantineStats.StatProfile::.cctor()`, same instruction count, and every differing instruction is the same `ldc.*` whose value goes straight into a numeric (not enum, not bool) parameter of the StatProfile constructor or of a `ValueTuple<int,int>` (melee overrides). Array sizes, element indexes, carrier enums, the `eChimps?` melee source, dictionary keys and strings may not change. |
| A5 | Leftovers of the IL injectors | Three shapes: (1) an attribute class named EmbeddedAttribute, RefSafetyRulesAttribute, Nullable(Context/PublicOnly)Attribute, IsReadOnly/IsByRefLike/IsUnmanaged/ScopedRefAttribute in a `*.CompilerMetadata` namespace, added or removed, that nothing outside that namespace references (custom attributes, signatures, IL, base types, locals, catch clauses are scanned); (2) `[CompilerGenerated]` on one side only of a property accessor whose body is equal; (3) `InitOnly` on one side only of an instance `<P>k__BackingField`. |
| A7 | A dependency built in another release (2026-10-16) | Kind `assembly-reference-changed` only: the reference's culture, public key token and flags are equal, and its version changed by the exact pair `dependencyVersions` declares for that assembly name. For a plugin built before a dependency update (the installed Roster 754c3a81 references SHCDESE 2.12.0.0 and BepInEx 5.4.23.4) and rebuilt from source against the installed one. The plugin's own IL is still compared member by member, so a call that binds differently shows up there; whether it links against the new release is G2 (AbiCheck), not A7. |
| A6 | Stack shapes the IL patches left | Both bodies are rebuilt as expression trees (stack simulated per block, values crossing a block boundary as `$out`/`$in`, effects kept in order by anchoring pending values in stack temporaries) and must be equal after the rules below. The report lists every rule application in `shapeNotes`, and what still differs in `shapeDiff`. |

### A6 stack-shape normalization

| Rule | Treated as equal | Exact or assumed |
|---|---|---|
| R1 | A `pop` of a side-effect-free load is dropped: constants, `ldarg`, `ldloc`, stack temporaries, `ldsfld`, and `ldfld` through `this` or through a pointer/by-ref argument | Assumed: the type initializer that an `ldsfld` might trigger, and a fault of the dropped dereference of an invalid pointer, are not modelled. Each drop is listed with that note. |
| R2 | `dup` of a stable value (constant, `ldloc`/`ldarg` of a variable whose address is never taken) and loading it again | Exact |
| R3 | A local stored once and loaded once later in the same block, never address-taken, is replaced by its value: a stable value when its variable is not stored in between; a value with effects only past pure stores (and none at all in a method with exception handlers) and only when everything the use evaluates before it is a stable leaf | Exact |
| R4 | A store to a local that is never loaded, or a stack temporary that is never read, of a droppable value is removed | As R1 |
| R5 | `castclass T` of a value whose static type is exactly `T` is removed | Exact |
| R6 | A local stored once, never address-taken, and loaded only after that store in its block is a value name, like a stack temporary (`var r = Make(); r.X = ...` equals the patch's `Make(); dup`) | Exact |
| - | A value every predecessor block supplies as the same stable leaf is that leaf in the next block | Exact |

Verified on the real shapes: the quiet recipe's `Drive` edit (L1, eb57a0a5) and all three heraldry graft
methods of d94b66b9 (sprite and standing sites) PASS against the IL a C# fold compiles to; the heraldry
fold written with the effects in another order is rejected (self-test f1, f2).

## Report

`--out` JSON (camelCase):

- `verdict` (PASS, FAIL, REVIEW, ERROR), `baseline` and `candidate` (path, SHA-256, size, assembly, and
  `compiler`: `compiler-version`, `language-version`, `define`, ... from the portable PDB, embedded or
  next to the DLL; `pdb: none` when there is none), `host` (gate runtime and `dotnet --version`),
  `allowlist` (path, SHA-256, plugin, pin, versions, entry count).
- `counts.byClass`, `counts.byKind`, `counts.byStatus`; `unexplainedMembers` (UNEXPLAINED or
  CLASS-MISMATCH), `needsReview` and `humanReviewed` (member, kind, diffSha256).
- `differences[]`: `member`, `kind`, `detail`, `status`, `allowlist` (the matched entry or
  `"UNEXPLAINED"`), `classCheck`, `humanReviewed`, `diffSha256` (method bodies), `baseline` and
  `candidate` (changed region per side, hunks separated by their `@@` header, at most 40 lines),
  `diff` (unified, instruction lines prefixed with each side's index), `shapeNotes`, `shapeDiff` (A6).
- `unusedAllowlistEntries`, `warnings`, `stats` (canonical types and raw TypeDef rows per side,
  `typeDefOrderIdentical`, methods, bodies, literals, generated members paired by content or order),
  `generatedRenames`, `normalization`, and `decompileDiff` when requested.

## What PASS proves, and what it does not

PASS proves that, after the normalization above, both assemblies declare the same types and members
with the same metadata, attribute and interface order, marshalling, forwarders and signature
encodings, and execute the same IL with the same constants, literals, targets and handlers, except for
the listed differences, each verified to have its class's shape.

PASS does **not** prove:

- **Runtime behaviour.** That is G3 (two windowless sessions, same save, compared log lines). G1 PASS is
  not in-game acceptance.
- **ABI.** Linking against the installed SE is G2 (`AbiCheck --native`), a separate run.
- **Anything outside the two DLLs**: assets, configs, info.json, the referenced assemblies, load order (a
  hard reference without a `[BepInDependency]` is compared as a reference only).
- **Type, method and auto-layout field order.** Reflection that enumerates `GetTypes`, `GetMethods` or
  `GetFields` in metadata order can behave differently (self-test fp05, fp06, fp09b PASS). Initialized
  fields are covered through the constructor (fp09 FAILs). No such enumeration, `[HarmonyPatch]` or
  `PatchAll` exists in the Units, Preview, Roster, Hoplite or Icon Bearer sources (review count).
- **Binding by generated name** (above, fp16 PASSes).
- **A6 assumptions**: a dropped `ldsfld` may differ in type-initializer timing, a dropped dereference
  of an invalid pointer would have faulted (R1, R4).
- **A3**: a removed R1 `conv.u1` assumes the owner high byte is 0; a human-reviewed A3 difference is a
  person's judgement, bound to its exact text by `reviewedDiffSha256`.
- **A2**: whether a type made internal is a linked helper that no other assembly uses is not decidable
  from the two DLLs; entries name exact types.
- **Equivalent IL outside these rules** (for example `ldc.i8` vs `ldc.i4; conv.i8`, reordered independent
  statements) FAILs. The gate is strict on purpose.

## Fold builds

- **Pin the compiler.** Every fold build uses SDK 9.0.311 with `global.json`
  `{"sdk": {"version": "9.0.311", "rollForward": "disable"}}` in the build folder (the muxer resolves it
  from the working directory). Units uses LangVersion latest, so the compiler follows whichever SDK
  is newest: the da5e9f37 recipe built with SDK 9.0.102 FAILs parity on
  `UnitCatalog/<CoveredGms>d#0::System.IDisposable.Dispose()` (newer Roslyn resets state in iterator
  Dispose), and with 6.0.428 on 7 members (review). `tools/abi/build_plugin_from_commit.py` does not
  pin it yet (outside this tool; note for the PLAN owner).
- The report records the candidate's compiler from its portable PDB. The r135 base csproj builds without
  a PDB (`pdb: none`); then record `dotnet --version`, run in the build folder, in the fold receipt.
- **Shapes and classes per step** (PLAN section 3):
  - Step 9 (L1): `VanguardPitchScoop::Drive` with the call deleted needs one A6 entry (verified on the
    review's L1+L2 fold: only Drive differs, and it PASSes under A6). Not the decompile-commit fallback:
    no C# reproduces the patch's loads + pops.
  - Steps 12 and 18 (heraldry, Units 5 sites, Preview 4): A6 entries for the grafted methods. Write a
    site whose sprite value has effects with a local first, `var s = frame.Sprite; r.sprite =
    SpriteArtwork.Resolve(r.color, s);`: the graft evaluates the value before `get_color`, and A6 rejects
    the inline form (f2-reordered). Sites with a plain local value can be written inline.
  - Steps 13 and 19 (DeferredArt): FrameArt getters written with the C# `field` keyword (LangVersion
    preview, per the review's probe) give the patched body but no `[CompilerGenerated]` and no InitOnly:
    A5 entries for the getters (`custom-attribute`) and backing fields (`field-metadata`). The
    `ByzantineStartupArt.CompilerMetadata` attribute types: A5 (`type-removed`). DeferredArt/DemandLoader
    made internal for linking: A2.
  - Steps 14 and 20 (FastHash): the `<ByzantineStartupHash.PrivateImplementationDetails>` class and the
    retargeted `ldtoken` need nothing (merged by content); the `ByzantineStartupHash.CompilerMetadata`
    types need A5.
- **Recipe notes from the review** (reported, not re-run here): folding L1 from source (OnMelee emptied)
  breaks the build under TreatWarningsAsErrors with CS0649 on `SentinelGameplay.Contact` fields and CS0169
  on `kills`; `#pragma warning disable CS0649, CS0169` fixes it without changing IL. Linking DeferredArt.cs
  needs `-p:DefineConstants=UNIT_LOADER`, a ByzantineTeamHeraldry reference and internal
  DeferredArt/DemandLoader (A2).

## Self-test

```powershell
py -3 tools/abi/ParityGate/tests/selftest.py                  # new work folder under %TEMP%
py -3 tools/abi/ParityGate/tests/selftest.py --skip-units     # fixture and adversarial cases only
py -3 tools/abi/ParityGate/tests/selftest.py --skip-fixtures  # real Units cases only
```

Offline, no package download beyond the NuGet cache. Everything is built in the work folder: ParityGate
and the test mutator (`--artifacts-path`), the fixture project and its variants, the adversarial cases
(csc from the pinned SDK against the net481 reference assemblies), and the real Units cases. A
`global.json` in the work folder pins SDK 9.0.311 and the self-test fails unless `dotnet --version` there
is 9.0.311. The game folder is only read. Nothing is deleted. Exit 0 = every case behaved as expected.

| Path | What |
|---|---|
| `tests/fixtures/Fixture` | fixture project (net481): planted-change targets, every generated-member kind, `Shapes.cs` (natural C# of the patch shapes), `Leftovers.cs` (CompilerMetadata types, auto-property) |
| `tests/fixtures/variants/*` | one-change overlays: c1-c8, a1-version, d-ordinals, a5-*, a6-pregraft, a6-natural-wrong |
| `tests/fixtures/allowlists/*` | allowlists of the fixture cases, including the misuse cases |
| `tests/fixtures/adversarial/<case>` | the review's false-pass pairs and the new class checks: `base.cs`, `cand.cs` or `mutate.txt`, `allow.json`, `expect.json` (verdict, exit, members, statuses, the finding) |
| `tests/fixtures/stubs` | BepInEx and SHCDESE stand-ins (only the attributes and the GameUnit fields the checks use) |
| `tests/fixtures/Mutator` | Mono.Cecil helper that applies the injectors' IL edits (Graft.cs sprite and standing shapes, quiet recipe remove-call, PID rename, accessor metadata, a reference version for A7) and the inverse edits on real DLLs |

Results, 2026-10-16 (A7 added): **85/85 as expected**: the 80 below plus five A7 cases (reference version
without an entry FAILs; declared PASSes with no unused entry; an undeclared pair and a changed public key token
are CLASS-MISMATCH; `from` equal to `to` is an allowlist ERROR), the mutated fixtures from the Mutator's new
`set-ref-version`.

Results, 2026-10-13: **80/80 as expected**, twice, from fresh work folders, with every input and output
hash identical in both runs. SDK 9.0.311. Tool source digest (`paritygateSourceSha256`: SHA-256 over the
csproj, Program.cs and src/*.cs with LF line endings)
`897e9428bc13bf61088ab453ca9e170911796243f61bca55573ffa68fd52d223`. Fixture base build `2197d652`
(it changed from 97248729 when Shapes.cs and Leftovers.cs were added).

| Case | Baseline -> candidate | Expected and got |
|---|---|---|
| a. identical; installed Units vs itself | 2197d652; 178aedb3 | PASS |
| b1. other PathMap, files compiled in reverse order | 2197d652 -> d0b5df40 | PASS, generated members renamed, TypeDef order differs (asserted) |
| b2. other SourceRevisionId: no allowlist / one A1 entry (no `versions` needed: only the `+revision` suffix) | 2197d652 -> 4d3301a1 | FAIL `A:assembly` / PASS |
| c1-c5 planted constant, literal, call, added method, swapped branches | 2197d652 -> deddfe44, eed90458, 707d0d8b, 943b5764, 98c8411a | FAIL naming exactly the member (and literals) |
| c6 `.cctor` constants: no allowlist / A4 outside ByzantineHopliteBalance | 2197d652 -> 211fc977 | FAIL / FAIL CLASS-MISMATCH |
| c7 `.cctor` literal under A4; c1 under A1; c1 under A4 | -> 95f4ff03, deddfe44 | FAIL CLASS-MISMATCH |
| c8 one RVA array value changed | 2197d652 -> 065b44f6 | FAIL: Alpha `.cctor` + one data field removed, one added |
| a1 version 1.2.3 -> 1.2.4: no allowlist / declared / declared as 1.2.5 | 2197d652 -> a956ab79 | FAIL 5 members / PASS (A1: 6, no unused entry) / FAIL CLASS-MISMATCH |
| d. same methods in reverse order (lambdas, closures, iterator, async, local function, anonymous type) | 2197d652 -> 67941caa | PASS |
| unused entry; wildcard; empty pin; plugin mismatch; CLI empty and 8-hex pins; full pins | - | PASS + warning; ERROR exit 1 (x5); PASS |
| decompile-diff failure | 2197d652 -> deddfe44 | FAIL kept, `decompileDiff.error` set |
| PID renamed to `<ParityFixture.PrivateImplementationDetails>` | 2197d652 -> d90b1f76 | PASS, 0 differences |
| A5 leftovers removed / one leftover still referenced | 2197d652 -> 9dc420a3; b6b1b006 -> 9dc420a3 | FAIL then PASS with A5 / FAIL: CLASS-MISMATCH (referenced by `Marked`) |
| A5 accessor metadata stripped / wrong shapes (event accessor, static readonly) | -> 772ea3d4; -> b48ad8f3 | FAIL then PASS with A5 / FAIL CLASS-MISMATCH x2 |
| A6 patched shapes (graft sprite x3, standing, remove-call x2) vs natural C# | 3288c3aa -> 2197d652 | FAIL 6 members, PASS with A6 |
| A6 wrong folds (effect order changed, effect dropped, value computed twice) | 3288c3aa -> 3abfdb6c | FAIL: those 3 CLASS-MISMATCH, the other 3 ALLOWED |
| A3 R1/R2 owner reads | decce37b -> c870c525 | PASS (A3: 2) |
| W1 numbers only / carrier enum (fp13b) / melee source / override key | 70f3c2f7 -> 85e45752, 5e1ef0ef, a6ab022e, 87eafeb1 | PASS / FAIL CLASS-MISMATCH x3 |
| fp01, fp02 x2, fp03 marshalling | 08f015e5 -> 05d21d7c, bfe2eedf -> 17e2fe43, 400a9cd0 -> 3cdccd08, ef8557aa -> 1e6e4d81 | FAIL naming the field or P/Invoke |
| fp04 attribute order, fp07 interface order, fp08 type forwarder | 561bfd94, 11d10a7d, f7e5d932 | FAIL `T:Pipeline`, `T:C`, `R:exported System.Uri` |
| fp05, fp06, fp09b, fp16 (documented limits) | 6ad3ad89, b474d9df, 71145dfb, 53f18c37 | PASS |
| fp09 initialized fields reordered | c41f0b1c -> d5034806 | FAIL `Settings::.ctor()` |
| fp10 A1 on non-version text; fp11 BepInDependency; fp12 AssemblyMetadata | 36e45fe4, 621d304e, 58ce1614 | FAIL CLASS-MISMATCH (only the real version literals and identity ALLOWED) |
| fp13 A4 on another `.cctor` | f8db65f9 -> 835852e2 | FAIL CLASS-MISMATCH |
| fp14 A3 on `hp > 0` -> `hp >= 0`: unpinned / pinned / wrong pin | 8de13e20 -> a1940b53 | REVIEW exit 3 / PASS with 1 human-reviewed / REVIEW exit 3 |
| fp15 CLASS-encoded `DateTime.FromBinary` | a7a3192f -> aa9c65f3 | FAIL `A:typeref [mscorlib]System.DateTime` |
| repro66 rebuild of the 940052eb recipe | - | da5e9f37, byte-identical |
| b-units: same recipe, other SourceRevisionId, PathMap, reversed compile order | da5e9f37 -> f475bf35 | FAIL `A:assembly` / PASS with A1; TypeDef order differs (asserted) |
| **e. da5e9f37 -> eb57a0a5** (and e2 L1 -> 6e80b9c7, e3 L2) | | **FAIL naming exactly L1 + L2** (below) |
| f1 real Drive: eb57a0a5 vs the same with the loads + pops removed | eb57a0a5 -> 546c3c93 | FAIL Drive / PASS with A6 (5 drops listed) |
| f2 real heraldry: d94b66b9 vs its graft sites in C# form / with the sprite value inlined | d94b66b9 -> 2e9a3a97; -> 32936529 | FAIL 3 methods, PASS with A6 / FAIL SetBodySpriteHook CLASS-MISMATCH |
| f3 real PID: 178aedb3 with Roslyn's PID class renamed | 178aedb3 -> e8d3ebee | PASS, 0 differences |
| f5 real FrameArt accessors: ce2c5759 with [CompilerGenerated] and InitOnly stripped | ce2c5759 -> 76f6546a | FAIL 4 members / PASS with A5 |
| f4 real Roster: BepInDependency("ByzantineHopliteBalance") 0.2.0 -> 9.9.9, one A1 entry | 754c3a81 -> 6a130a5e | FAIL CLASS-MISMATCH (the review's false pass) |
| g. ported HEAD (port214.py on 756ea49e, same runtime/units, shared, fire-siphoner-flame as HEAD) vs installed | 178aedb3 -> f1597cf9 | FAIL; 207 vs 176 TypeDefs (the 31-type gap; 206 vs 176 canonical, the two PID classes count once); the only added type is `GarrisonReceiptBridge/<GoodsMatch>c__DisplayClass#+0` |

Inputs for e and f: da5e9f37 is rebuilt by `docs/issues/rebaseline-20261012/scripts/repro66.py`;
eb57a0a5, d94b66b9, ce2c5759 are found by SHA-256 in `BepInEx/plugins_archive`; 6e80b9c7 (never
installed) at `C:/CodexArtWork/vanguard-game-r137-runtime/ByzantineUnits.dll` (e2/e3 are skipped when it
is absent).

**Finding for case e (attribution).** Unchanged from version 1: 13 differences, all UNEXPLAINED.
L1 (quiet recipe ff3cefd2): `SentinelGameplay::OnMelee` (333 lines only in the baseline),
`SentinelGameplay::.ctor` (one `ldstr`), `VanguardPitchScoop::Drive` (the `SoundAtDelegate::Invoke` call
became five `pop`: 1 line against 5), `EditorPanel::OnByzantineClick` (`StartScrollSwish` ->
`QuietPageTransition.Begin`), the added type `QuietPageTransition`. L2 (R80 958b21f1):
`SentinelMeleeAnimation::ArtSlot`. 7 string literals, each used only by those members. The decompile diff
shows the same four files plus `ByzantineAudioQuarantine/QuietPageTransition.cs`.

### Manual run over the rest of the installed chain (not part of the self-test)

Each installed predecessor (by SHA-256 in `BepInEx/plugins_archive`) gated against its successor with no
allowlist, version 2. Attribution is unchanged from version 1; literal additions omitted.

| Layer | Pair | Differences named (besides string literals) |
|---|---|---|
| Units L3 r139 gait | eb57a0a5 -> 9773471b | `TryReadVanguardMotion` added; `RemapChanged`, `SetBodySpriteHook` bodies; `T:VanguardGait` added; BepInPlugin version |
| Units L4 F-07 | 9773471b -> c86d8818 | `FireSiphonerRange::.ctor`, `Acquire`, `UnitsPlugin::Awake`; `planMove` -> `planner`; `FireSiphonerPlanner` and its display class added; `PlanDelegate` removed; const `Version`; `A:assembly` (identity and attributes); BepInPlugin version |
| Units L5 heraldry | c86d8818 -> d94b66b9 | `UnitArtLoader::Load`, `LoadTexture`, `ReleaseGhost`, `SetBodySpriteHook`, `TryDrawStockCheer`; `R:ByzantineTeamHeraldry`; `A:assembly`; BepInPlugin version |
| Units L6 DeferredArt | d94b66b9 -> ce2c5759 | `UnitArtLoader::Load`, `FrameArt::get_Sprite`, `get_ChopMaterials`, `SetBodySpriteHook`; 9 `ByzantineStartupArt` types (2 of them CompilerMetadata, A5); BepInPlugin version |
| Units L7 FastHash | ce2c5759 -> 178aedb3 | `AtlasManifest::Sha256`, `DeferredArt::LoadTexture`, `DemandLoader::ReadPage`; 8 `ByzantineStartupHash` types (2 CompilerMetadata, A5); the `<data 3 sha256=BA7816BF...>` field and its `__StaticArrayInitTypeSize=3` under the merged `<PrivateImplementationDetails>`; `R:module bcrypt.dll`; BepInPlugin version |
| Preview R50 | 3655b786 -> 78cadf0e | `ForGlobal`, `IsCompleteAtlas`, `PreviewCatalog::.cctor`, `SpriteSwap::Refresh`, `SetBodySpriteHook`; added `DenseSlot`, `TryReadDig`, `TryDigSlot`, `RefreshDigTrack`; BepInPlugin version |
| Preview heraldry | 78cadf0e -> df670476 | `PreviewArtLoader::LoadTexture`, `ReleaseHopliteGhost`, `ReleaseBorderRiderGhost`, `SetBodySpriteHook`; `R:ByzantineTeamHeraldry`; `A:assembly`; BepInPlugin version |
| Preview DeferredArt | df670476 -> 48115a0c | `FrameArt` getters, `PreviewArtLoader::Load`, `HopliteAppearanceArt::Release`, `SetBodySpriteHook`; 9 types added; BepInPlugin version |
| Preview FastHash | 48115a0c -> 4f4908f8 | `Preflight`, `VerifyHashes`, `DeferredArt::LoadTexture`, `DemandLoader::ReadPage`; 8 types and the merged PID data field; `R:module bcrypt.dll`; BepInPlugin version |

The review's fold simulations, re-gated with version 2: the L1+L2 fold (sim1, aaf89dfc) against
eb57a0a5 differs only in `Drive` and PASSes with one A6 entry; the FastHash simulation (sim7,
b0eee797) against 178aedb3 no longer shows the PID class, its nested type, the moved data field or the
`FastHash::Create` `ldtoken` retarget, and its four CompilerMetadata types are ALLOWED under A5.

## Review disposition (2026-10-12 reviews of version 1)

| Finding | Severity | Disposition |
|---|---|---|
| A1 masks any version-shaped text, one entry covers several differences (fp10-fp12, real Roster) | major (both reviews) | Fixed: declared `versions`, carriers only, entries per member + kind |
| A3 accepts any body with exit 0 (fp14) | major | Fixed: R1/R2 machine check; otherwise REVIEW exit 3, or a pinned `reviewedDiffSha256` |
| L6/L7 folds cannot PASS (PID, CompilerMetadata, accessor metadata) | blocker | Fixed: PID merged by content; A5 |
| Drive and heraldry shapes only via A3 or decompile fallback | major | Fixed: A6 (verified on the real DLLs); README no longer offers the fallback for them |
| Compiler not pinned or recorded | major | Fixed in the gate (PDB compiler info, host SDK, pinned SDK in the self-test, README rule); `build_plugin_from_commit.py` is outside this tool: note for the PLAN owner |
| A4 not limited to W1 (fp13, fp13b) | minor (both) | Fixed |
| A2 not limited to linked helper types | minor | Not changed: entries name exact types; "linked helper" is not decidable from the two DLLs (documented) |
| MarshalInfo by native type only (fp01-fp03) | minor (both) | Fixed |
| CLASS vs VALUETYPE lost (fp15) | minor | Fixed (per external type, from the raw signatures) |
| Order not compared (fp04, fp07; fp05, fp06, fp09b) | minor | Fixed for attributes and interfaces; type, method and field order documented as not proven |
| Exported types (fp08) | minor | Fixed |
| SHA-256 pins accept prefixes and empty strings | minor (both) | Fixed: full 64 hex only |
| README: generated-name binding, hoisted locals, TypeDef-order claim, 87b56848 not run | minor | Fixed: README corrected; TypeDef order asserted; ported-HEAD case added |
| Branch targets as absolute indexes; joined hunks | minor | Fixed: labels; hunk headers in the snippets |
| decompile-diff exception turns the verdict into ERROR; backslashes | minor | Fixed |
| Self-test builds the tool inside the checkout | minor | Fixed: `--artifacts-path` in the work folder |
| Fold recipe notes missing | minor | Added (above, marked as reported by the review) |
| Found while fixing: a member with a pointer type (`GameUnit*`) could not be allowlisted (the wildcard guard refused its `*`) | - | Fixed |

## Files

| Path | What |
|---|---|
| `ParityGate.csproj`, `Program.cs` | CLI, report, verdicts |
| `src/Naming.cs` | owner + content pairing of compiler-generated members, canonical names, PID naming |
| `src/Render.cs` | stable text for types, members, attributes, constants and marshalling |
| `src/Il.cs` | IL normalization, labels |
| `src/StackShape.cs` | expression form of a body (A4 consumers, A6 normalization) |
| `src/Inventory.cs` | what is collected per assembly |
| `src/Metadata.cs` | signature encodings and PDB compiler info (System.Reflection.Metadata) |
| `src/Compare.cs` | differences |
| `src/Allowlist.cs` | allowlist loading and the class checks |
| `src/TextDiff.cs`, `src/Decompile.cs` | line diff, `--decompile-diff` |
| `tests/selftest.py` | self-test runner |
| `tests/fixtures/*` | fixture project, variants, allowlists, adversarial cases, stubs, mutator |
