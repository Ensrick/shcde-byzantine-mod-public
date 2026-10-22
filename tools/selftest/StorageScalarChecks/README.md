# Storage scalar probe checks

This portable BCL fixture links the actual selftest guard, snapshot operation,
scalar policy and descriptor policy. Run `dotnet run --project tools/selftest/StorageScalarChecks -c Release` with the existing pinned SDK9.0.311.
`SelfTestSourceRoot` and `SnapshotSourceRoot` can select explicit reviewed sources.
Expect exactly54 named PASS lines, the54/0 summary and the boundary-doubles marker.

The cases exercise the explicit S0/run-token guard, descriptor-phase ordering,
one-attempt gate, seven-address validation and operation cleanup. They include
failed acquisition, late validation failure before any read, read/post-check
failure, signed values and release failure without masking the primary error.
The OS loader, mappings and native reads are counter-bearing boundary doubles.
Passing does not establish Windows loader lifetime, actual memory safety, world
validity or coherent placement state.

The separate `-S3StorageSnapshot` runtime opt-in reads seven sequential raw cells
only after its concrete held-module checks. It is mutually exclusive with
`-S3PrepareOnly`; the latter retains zero scalar reads. Neither mode installs or
invokes the helper, Original or an active hook, or opens an editor map.
