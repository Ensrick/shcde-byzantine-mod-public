# Third walking frame lost raster coverage

2026-12-10. Cataphract full-variant export remains open under U-CAT-05. The
installed Cataphract build is still the single-appearance test with both weapons.

## Failed native attempt

The exact independent resident3 role ran source
`d50758ee502b7f876ae52a696a47d3c6c1bbe0b0`, using the approved `lance_walk`
frames 0–2 as source and a fresh isolated bank. It produced provisional frames 0
and 1 in 41.875 and 30.578 seconds. Each used 24 films for its 592 appearance
views and emitted 48 shadow packets. The construction profile took 70.531
seconds. The worker recorded 55 render and finish calls, with film 55 returning
direct fields for a 1536×1034 extent. The first omitted packet on the preserved
frame 2 spool was `core_lamellar_steel`, facing 6, in the 14-context core/horse
film. All 84 preceding records were checked against the exact catalog order,
extents and packet digests. Seven concurrent encoder failures report empty
coverage. The original packet for the first omitted component contains
24,150 pixels with positive alpha.

The worker exited 1 and failed the window. Supervision took 252.304 seconds
and closed its Job, with no cleanup errors or watchdog trip. Root closed its
owned Job and restored the restrictive HOLD to its exact prior SHA
`099d19840ebb5b6b6cd23980d218a231be1462db90b318dcc9773573b0b55381`.
The failure was raised by raster coverage validation. Reported peak inner Job
commit was 6,465,196,032 bytes and the minimum available host physical memory
was 9,055,911,936 bytes. These figures do not establish why coverage went
missing.

The exact attempt is retained at
`_work/cataphract-fast-export-20261102/ordinary_resident3_20261210_1`.

| Evidence | SHA-256 |
| --- | --- |
| Worker END | `d018c797fab221ad1be4d52298f5706b08745b0884331c466aecccef644b1371b` |
| Worker stderr | `b0656d102667b8e7f0161a0113b4ac12db39b5437d41edb8c1ae08df5086b661` |
| Failed phase 2 spool | `98e0965815472861420ece4b6561f9bbc8608791cdd5df4b9b6fd0a24583de55` |
| First omitted packet audit | `f9a99a5381eb9acddffda031c3236e81b8dc1d60ae67e8c3fa0d2d2133ed9273` |
| Outer owner result | `b4b8d6f85d0ac2bdad2542d559a60ff9fe20a2b7994eea096952b01af21048d4` |
| Root exact HOLD restoration | `70acc06a5f6e7bb8339436f97b26308eb72b41eaffa1560d3cebc750a5baa180` |

The audit is under `_work/cataphract-resident3-20261210`. The file-only
comparison oracle in the sibling framework project
`.local/autonomous-20261130/cpu-runs/cat-resident3-phase2-reference-20261210-1`
authenticated all 640 original same-frame packets, 27,639,017 encoded bytes.
The oracle SHA is `6fe9d5e9ba8db5c7bbae304c238d14ea03974cc21974702dc92cae99471163eb`.
No packets from the failed run receive closed-bank or installation credit.

## Correction and next test

The field reader now names the first unusable native PBR2x tile before sending
it to the packet encoder. Its report contains source frame, case and facing,
film and crop extents, full-film alpha peak, tile AOV weight peak and transport.
The shared encoder continues to reject empty components. The actual Python
field path with a native render API double proved that the old reader accepts
the blank tile. The regression then passed through the revised field boundary.
All 42 pool and 18 packet pipeline checks passed. That is failure containment
and diagnosis. It does not restore pixels.

The next native check should use the newly isolated frame 2, facing 6 core/horse
film, and record full-film and per-tile coverage. Use the same frozen case order,
camera, seed, 64 samples, meshes, physics and packing. Compare direct passes
against the original stock-render EXR path. Establish fresh direct coverage
first, then test a retained pose transition only if needed. A fresh direct pass
with complete coverage would narrow the failure to resident state or its warm
history. A repeatable direct-only loss would narrow it to direct transport or
its render-engine route. Loss in both routes would require comparing staged
viewport/render draw sets and their projected bounds with the untouched
original. Each check needs a fresh separately reviewed scope and positive
retirement. Preserve all prior data, strict depth/TEAM comparisons, approved
animations and in-game acceptance requirements.

The [affected-film observer](../../phase2_coverage.py) selects the existing
1536×1034 original-layout film, observes Combined alpha plus weight, depth
numerator and TEAM before cropping or normalization, and keeps detached counts
and checksums for all 14 contexts. It has explicit stock and current capture
adapters. Three offline tests passed field discrimination, extent rejection
and selection of the existing plan. Native owner wiring and a real matched
readback are pending.
