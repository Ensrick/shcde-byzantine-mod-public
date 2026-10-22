# Placement storage descriptor checks

This portable BCL fixture links the actual `runtime/selftest/src/S3PlacementStoragePolicy.cs`.
Run `dotnet run --project tools/selftest/PlacementStorageChecks -c Release` using the existing
pinned SDK9.0.311. `SelfTestSourceRoot` or `StoragePolicySource` can select an explicit reviewed source.
Expect exactly19 named PASS lines, the19/0 summary and the no-pointer/OS-call marker; any mismatch fails.

The cases cover image/address bounds, PE virtual extents (including data beyond raw-file bytes),
partial and complete section overlap, and committed readable image-mapping classification.
The fixture uses synthetic byte arrays/descriptors only. It does not load the game, query mappings,
read pointers/scalars or establish actual storage/world lifetime. The separate opt-in native S0
probe reports observations; descriptor collection passing is not scalar-read admission.
