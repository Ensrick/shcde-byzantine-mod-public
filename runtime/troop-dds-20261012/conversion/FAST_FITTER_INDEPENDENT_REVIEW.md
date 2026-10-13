# Independent final fast fitter source and closure review

Result: **PASS** for the exact final eight source files, retained control data,
compiled binary and bounded manufactured entry-point replay. Actual atlas,
corpus, deployment, native rendering and author acceptance remain pending.
This review is outside the fitter source directory so its exact eight-file
membership remains unchanged.

## Exact subject and evidence

The final handoff is
`_work/bc7-dds-20261012/fast-fitter-private/FINAL_HANDOFF_CLOSURE_FIX.json`,
SHA-256 `b978b14a3a84f9c3081c9e275a99f2033f493396cd0d2b3fbc37f452a7e490ca`.
All eight current raw source files were independently verified:

| File in `fast_bc7_fitter/` | SHA-256 |
| --- | --- |
| `build.py` | `d9ee266a712a486bb6c6eb96a2048180c15024092a038c0259098a32eb5a94a9` |
| `controls.py` | `85ef9308345845ed03e7680e948debd5436d0b927128720344b8596956ec7354` |
| `Codec.cs` | `f0cd6e382bd40d09eea88a024f47833a61e668fcdaa73797ddb4a9574f1fbb56` |
| `Program.cs` | `c66e1794ebc4e0b8675c57253cec790f624f05518cb15b80f9c15d985af75c10` |
| `FastBc7Fitter.csproj` | `433c1b41a85cf63f5c92efe9d5b8172eb55f8b069ed3c7fd9dd2cc19175b6360` |
| `global.json` | `9fef5e188802d0ddede67b86b58221a3a8e0f06423d0f614200a09c5db2053f2` |
| `INTERFACE.md` | `80beac397e03f4d4bd9322bad7b60933ba170bb0b835b236275790d6dcd7a00a` |
| `README.md` | `4ce263b9001c4a63aa697dd47895fcbe296f3ea94301b7364dd26075ebcc0533` |

Retained build-7b receipt SHA-256 is
`229063a5753943dcb61a45321b224b3748c882ee321736fb1c826f8d9f408bfa`; binary
SHA-256 is `41881317720a275a4e1ec4b6f35f60ffc71d4acf3db82ebd2687b88b09d408d8`.
The full controls receipt is
`22563d178e89ab30ca48f67295ffd3b3368173a3b15460664271bdeae1c0a4d1`, with
104,263 checks and 2,083 original tiny-block fit rows byte-identical to the
retained historical rows. Closure regression receipt is
`ecbe0a5a3c3200455826faf273a8c00377fa1361ad4a04758dc29c0c06dfb3bd`.

The independent evidence is retained under
`_work/bc7-dds-20261012/fast-fitter-private/independent-closure-final-2/`.
Its `RECEIPT.json` SHA-256 is
`65b56a93c3ac8975959cc1e1e1932f3817d8bd1b92fc856b3399e1e9a71778dd`.
The reviewer rehashed 5,036 declared source/compiler/runtime/Python/data file
bindings before and after. All matched. The retained 104,263-check evidence was
rebound rather than broadly rerun. The exact final binary independently matched
48 manufactured pack/anchor records and two manufactured colour/mask fit records
in two fresh processes with deterministic candidate rows, exact headers/footers,
runtime 9.0.13 and JIT policy zero. No original atlas pixels, page DDS, official
encoder, game or production write was involved in that independent replay.

## Closure and protocol conclusions

The early-import provenance finding is closed by the final two wrapper changes;
the other six source files retain their historical identities. Each wrapper
captures its declared bytes/path before external execution. Helpers execute
captured source with expected hashes and disk checks. NumPy/Pillow Python modules
execute captured bytes, bypass bytecode and refuse uncaptured extra/missing
members and preloaded packages. Full declared source/package/native/compiler/
runtime/input inventories are captured before execution, held with Windows
read-sharing-only locks and checked afterward.

The regression reproduces substituted execution hidden by subsequently restored
disk bytes, then verifies captured execution and stale-source, changed-disk,
private-wrapper mutation, locked mid-run change, pin-race, wrong declared path,
preloaded-package and uncaptured/poisoned-package refusals. The interpreter,
stdlib/bootstrap and native-extension OS loader remain explicit trust boundaries;
captured Python execution is not claimed as captured native execution. Read locks
prevent declared input write/delete substitution while those paths execute.

The build compiles only explicit `Codec.cs` and `Program.cs`, excludes implicit
source globs/build output imports, disables build servers and binds the actual
9.0.311 SDK and 9.0.13 compiler/reference/runtime files. It has no NuGet dependencies.
Worker execution uses `dotnet exec --fx-version 9.0.13 --roll-forward Disable`.
Fit execution sets and verifies `DOTNET_TieredCompilation=0`. Header/footer fields
bind source input, binary, runtime, count, configurations, budgets and native row
order. Malformed fields, duplicates/IDs, counts, paths/reparse points and partial
responses cannot produce a valid success footer.

Mode 4/5 packing, rotations/anchors, decoded bytes, hard-alpha fields and original
weighted objectives remain inspectable and independently tested. The managed
seed/refinement algorithm intentionally differs from NumPy SVD; deterministic
managed output does not imply identical fit solutions or complete-frame quality.

## Preserved results and remaining gates

The first independent attempt remains under `independent-closure-final-1`.
Its whole-document before/end assertion incorrectly included before-only
provenance annotations. The corrected comparison checks the intended `files`
and `toolchain` domains, which were equal. No worker ran in the failed attempt;
it establishes no fitter failure and was not overwritten.

Historical build-6/controls-4 and its earlier import-closure limitation remain
preserved. Historical 1.0635 ms/block, later reuse 0.8444 ms/block and final closure
0.7241496 ms/block are separate tiny-block measurements. The final observation
meets that fitting target; it does not predict full-page/corpus IO, selection,
decoder/gate costs, parent peak memory or actual live startup improvement.

These exact raw working-source identities still require a committed-export
build/control binding. The separately reviewed generic corpus adapter must retain
actual binary/header/footer, source/runtime/dependency and original native input
proof. Actual page/corpus quality, complete software frame gates, promotion,
native rendering and the author's acceptance remain pending. This source PASS
does not authorize page processing or release.
