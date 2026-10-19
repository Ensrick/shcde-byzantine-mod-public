<!-- byzantine-defect: FWP-ABI-01 -->
# Recognize the mounted controller's strict live-entry span

State: source correction qualified offline. FWP-ABI-01 remains open for its
other unsupported native-site shapes. No runtime hook was changed.

MountedHybrid.Check compares 32 live entry bytes with the native image.
AbiCheck previously annotated this call with the ordinary 16-byte inferred
window. A foreign hook at entry+20 or entry+31 therefore escaped the tool while
the production guard would refuse it. Its separate 64-byte disk-image hash is
not evidence of live-byte ownership; RequireCallable also deliberately permits
entry detours. Widening those ranges indiscriminately would create false
conflicts.

The correction gives NativeSites one narrowly scoped helper. It recognizes the
complete supported release-IL body: allocation and copy of 32 bytes from
module+rva, a zero-based full-length comparison with image[rva+i], and throw
on mismatch. Branch destinations, signatures and selected framework owners are
checked. A method name, partial instruction sequence or same-name local
Marshal.Copy cannot grant ownership. Unsupported bodies retain the existing
16-byte annotation. The tool does not interpret arbitrary loops.

The maintained native-site fixture preserves all 35 existing assertions and
adds 15 meaningful cases: bytes+20/+31, adjacency at+32, renamed strict helper,
image-only and call-only guards, altered loops/copies/indices, and a fake
framework owner. The original extractor fails six expected assertions; the
correction passes all 50. Two separate public-extractor probes read the actual
installed MountedHybrid DLL and report its entry changing from 16 to 32 while
both actual call-only sites remain 16. Native executable-range membership in
that probe is synthetic; no native memory is patched or game started.

Evidence:
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/abi-live-span-1/FINAL_CANONICAL_HANDOFF.json`.
Earlier fixture primitive-signature and private-reflection failures are retained;
the final public-extractor proof does not relabel them. The canonical files
match the reviewed tested bytes. Shared ABI tool binaries are not replaced by
this source integration; a future committed build remains an explicit step.
