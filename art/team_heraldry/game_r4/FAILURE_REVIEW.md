# R4 offline gate failures

The preparation initially assumed an `IconBearerAttacks` directory. The actual
private loader uses the installed controller's `attacks` and `victory` directories.
The read-only preparation refused before any game write; the corrected resolver
requires exactly one installed provider and both banks.

The first offline runtime graft refused at its atlas-loader type lookup. Source
inspection identified `ByzantinePreview.PreviewArtLoader`, rather than the guessed
`PreviewArt` type. No candidate DLL was produced and no game bytes changed. The
original graft build and pinned baseline remain in the R4 external runtime directory.
Failure: `InvalidOperationException: Sequence contains no matching element`,
Graft.cs line20. Correct the exact named type and require one loader return plus
four Preview sprite assignments. Units and private Icon Bearer have three each.
The compiled scope audit must preserve every unrelated method, field/layout,
resource and dependency before a candidate can be installed.

This is a self-audit. Unity rendering and the author's game verdict remain
separate from offline compilation, scope and simulated-boundary tests. All four
work items remain open; no game test or color acceptance is claimed.
