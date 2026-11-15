# Medium world-load and build-reference verification

This is a maintainer record for the proposed source changes of 2026-11-14.
Nothing in this record establishes installation or native load acceptance.

## Existing load contract

The registered `ByzantineMediumEconomy` load callback replaces the preceding
world's state under the existing engine `Gate`. Its clear-then-decode behavior is
now expressed by `MediumState.LoadReplacingWorld`. Malformed incoming data still
throws after clearing the active racks and batches. Direct `MediumState.Load`
continues to parse into a candidate and preserve its prior state on failure.

These are different boundaries. Retaining the previous world's ledger in the
registered callback could carry that world's identities into another map.
Script Extender's managed source dispatches incoming records at both load Pre and
Post; unload notifications can be suppressed. This source trace does not prove
which native load routes run in a particular game session.

The existing checks now call the actual replacement method. Distinct A/B worlds
contain two racks and Forging, Ready and Carrying batches. Tests cover exact valid
replacement, truncated incoming data, null/empty data and simulated
Pre–unload–Post delivery without duplicate state. Original parser tests remain.

## Build reference correction

The first normal plugin compilation selected eleven reference DLLs from
`goods-integration/checks/bin/Release/net481`, ahead of the project's declared
HintPaths. Ten matched their intended bytes; `SHCDESE.dll` was version 2.14.1
instead of installed 2.14.3. The SDK's candidate-file search precedence explains
this observed selection. That compilation failed qualification and is retained
as evidence; it was not installed.

`ByzantineArmorerUI.csproj` now limits `AssemblySearchPaths` to declared HintPaths
and the selected target framework. Missing dependencies must fail resolution
rather than silently use nearby outputs. All 17 declared HintPaths remain intact.
This is an intentional build-input correction. It changes neither save schema nor
the set of production sources and adds no native hook.

## Executed checks

- Original maintained checks: 2,761 Medium assertions. Candidate: 2,768. Other
  summaries stayed identical: selection 37, visual plan 4,989, market 17,474 and
  startup failure injection 60. The startup fixture replaces game parts.
- Both checks compilations: SDK 9.0.311, net9.0, 13 sources and 164 references.
  Actual Csc arguments, before/after inputs and DLL/PDB publication were checked.
- Strict private plugin qualification passed in 16.531 seconds. The subsequent
  normal canonical-project build passed in 7.906 seconds, without source
  substitution or a reference-search property override. Its actual net481 Csc
  inputs contained 16 sources and 131 references, including all 17 declared game
  HintPaths and no goods-check-output reference. Both builds had zero warnings
  and errors; member ABI checks passed against installed SE 2.14.3.
- Scoped Cecil metadata showed the constructor registering the load delegate,
  that callback entering/exiting `Gate` through a finally block, and the new
  method calling Clear before Load. The target assembly was not executed.

The two-core jobs used a 1 GiB process/2 GiB aggregate commit ceiling and a sampled
4 GiB physical/commit desktop floor. Peak aggregate commitment was below 175 MiB.
All worker identities, terminal handles and empty Job closure were verified.

The fresh official dependency gate reported SE 2.14.4 available and installed
2.14.3 outdated. Updating remains a separate approved-bundle transaction; these
are offline source results, not a release-currency or runtime handoff claim.

No private-ledger import, storage marker/reader change, malformed-byte retention,
consumer cutover, stock policy, installation, art or acceptance state changed.
Medium's unfinished batches and Fish's full voyage/cargo/crew/RNG state still
require the complete lossless integration. No extra live commit acknowledgement
is required by the demonstrated cold-load consumers.
