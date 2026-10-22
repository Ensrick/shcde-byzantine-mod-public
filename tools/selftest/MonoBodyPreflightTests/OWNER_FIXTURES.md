# Durable guard / diagnostic / owner-policy regression source

Prepared source only; no build or test was run while preparing these files. No standalone project, operator, package, copied corpus, or new framework is introduced. Use the existing bounded offline host/compiler pipeline after an exact frozen-scope grant. No canonical/install/native activity is authorized here.

## Owner / guard host recipe

Parameterize REPO (canonical repository or selective committed export), ENTRY (exact reviewed S1DdsLoadedBodyPreflight.cs, overridable for a private overlay), TESTS (this directory), OUTPUT (fresh owned short output), and the existing approved SDK/cache/environment/Job recipe. Compile net481 executable, LangVersion latest, Optimize=false, TreatWarningsAsErrors=true, EnableDefaultCompileItems=false, GenerateAssemblyInfo=false, GenerateTargetFrameworkAttribute=false, ImplicitUsings disabled, no new packages, normal framework mscorlib/System/System.Core references only. Explicit Compile inputs:

- TESTS/OwnerFixtureProgram.cs
- TESTS/OwnerFixtureBoundary.cs
- TESTS/OwnerDiagnosticCases.cs
- TESTS/GuardCases.cs
- ENTRY
- REPO/runtime/selftest/src/SelfTestGuard.cs

Run the emitted executable with no arguments once, under the existing frozen bounded Job after review. Success requires exit0, MONO_BODY_GUARD_SUMMARY groups=12 passed=12 failed=0, OWNER_DIAGNOSTIC_SUMMARY groups=18 passed=18 failed=0 and final comparer_calls=0. Capture actual compiler inputs/arguments and closing hashes with the existing pipeline. Bookend source/reference hashes, process identities/handles, child environment/registry and output bounds. A first unexpected failure stops; never repair/replay automatically.

Do NOT link the actual DdsFactoryLoadedBodies.cs into this owner profile. OwnerFixtureProgram.cs deliberately supplies a comparer hard sentinel (Calls increments and throws if reached). The owned UnityEngine.Texture2D metadata in that file is a fake with one widening-prone Raw signature and one exact Apply signature at wrong tokens. No constructor or method on that fake, any selected DDS target, or any Hook is invoked. OwnerFixtureBoundary.cs supplies owned SelfTestRun/Evidence stubs; actual Tick/Finish, Unity Mono, the preloader, loaded origin, and Evidence persistence remain separate integration boundaries.

## Covered finite source contract

GuardCases preserves the twelve actual-guard activation/default-off/token-negative cases as readable durable source. OwnerDiagnosticCases has the prior eight diagnostic/strict-path groups plus ten changed-policy groups: selected six config values, semantic booleans/UTF8-BOM/ordinary whitespace and unrelated saves, each selected wrong/missing/duplicate setting, duplicate selected sections, malformed/whitespace-bearing section tags, NUL/UTF8/input/line bounds, missing/duplicate already-loaded owner, explicit Core versus other-five mode receipts, default-binder widening rejection and wrong-token refusal. Positive strict path admission and a different-root refusal invoke only the source-owned private validator for the fixture's own file. Getter faults are independently injected through the same bounded production reader. No values are inferred from expected fields.

The actual rewritten-Core admission requires exact canonical Core bytes/loaded identity/MVID/module/scope, strict exact already-loaded Preloader and Cecil metadata/path/disk, and selected config semantics. Raw Location/CodeBase is diagnostic; it never chooses or excuses this mode. Owner rows explicitly label disk_sha256_scope=canonical-disk-file and loaded_image_sha256_checked=false. Config read bytes/SHA are observations, not an admission hash. The actual selected Raw/Apply positive runtime tokens/body proofs belong to the separate serialized-body host described by the combined README/SERIALIZED_BODIES.md; owner tests intentionally do not replay that comparer.

For the real-comparer body host, omit OwnerFixtureProgram.cs (its sentinel/fake metadata must not be present). Link the actual reviewed helper plus the separate body profile and its exact references. OwnerFixtureBoundary.cs may be reused if that profile also links the entry/guard, but the body's selected-method/loader boundaries and actual helper are independently explicit. No unchanged20/33 fixture replay is implied.
