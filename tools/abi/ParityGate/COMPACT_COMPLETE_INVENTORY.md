# Compact complete inventory

The auxiliary PG2 producer changes only `InventoryJson`'s `WriteIndented`
option from `true` to `false`. The projected fields, normalized method bodies,
comparison algorithms, normalization and 8 MiB output guard are unchanged.
Whitespace inside JSON strings is preserved by the serializer.

The original deterministic `734f3e3b…` producer refused the complete current
Units baseline/candidate inventory with `full inventory exceeds8MiB; no partial
admission`. Its ERROR report and failed owned execution remain preserved. A
report without the complete paired inventory cannot admit a source scope.

This is a proposed auxiliary producer correction. Its committed source,
independent source review, genuine deterministic two-build compiler proof,
source/capture domains and bounded actual comparisons must be qualified before
release evidence can use it. No old tool hash or successful receipt is relabelled.

The regression requires a genuine complete Units output under the unchanged
8 MiB bound. For providers with existing complete inventories, parse both
inventories and require exact object equality, including every body and field.
Keep the original unfiltered raw verdicts; formatting does not accept parity,
source scope, ABI, lifecycle QA, runtime behavior or installation.

Production provider commit `46bdab0b81a794db12857e41b9ce7ccce7b3db0c` and its
five closed DLL/PDB builds remain separate from this tool's source commit.
Any later helper/recipe qualification must identify that compiler commit
explicitly rather than relabelling its evidence.

Independent source review `7388d160…` verified the unique reversible bool span,
all complete projection fields and the unchanged cap/write protocol. Actual
compact serialization and parsed-object equivalence remain pending.
