# Exact native shadow batching candidate

This source-only candidate removes Python calls per triangle. It preserves the
installed Pillow12.3.0 L-mode polygon engine, native1/32px decode,3x binary masks
and the caller's original final Lanczos/149-alpha/CSH1 encoder. No render phases,
facings, source triangles, materials or animation settings change.

The installed `_imaging` DLL exports only `PyInit__imaging`; calling an internal
address would depend on a private binary layout. Instead, `pillow_polygon.inc`
contains unchanged licensed excerpts from the official [Pillow12.3.0 Draw.c](https://github.com/python-pillow/Pillow/blob/12.3.0/src/libImaging/Draw.c).
`UPSTREAM.json` records the complete source and excerpt hashes. The original
copyright header and [MIT-CMU license](https://github.com/python-pillow/Pillow/blob/12.3.0/LICENSE)
are retained in this directory.

`batch.c` supplies an L-only image adapter and the original filled-triangle edge
setup with stack-owned three-edge storage. The common polygon engine retains
its float scanline/intersection arithmetic and allocators. Exact dyadic float64
decode and truncation occur once per vertex in C, followed by the same float32
conversion as ImageDraw's Python-integer coordinate input path (including its
large-coordinate precision loss). The source boundary is
[`path.c::assign_item_to_array`](https://github.com/python-pillow/Pillow/blob/12.3.0/src/path.c),
followed by the integer cast in `_imaging.c::_draw_polygon`. Each call validates all
topology before writing, limits vertices/triangles/canvas allocation, writes
only the caller-owned byte mask, and releases its row/pixel buffers. A failure
discards the bridge-owned result. No Pillow/Python internal pointers are used.

Before invoking the unchanged engine, the batch loop skips a triangle only when
all vertices lie inside the canvas and its inclusive pixel bounding box is
already255. The original projector guarantees native vertices are inside.
Outside/extreme inputs always use the original engine because float scanline
cancellation can draw beyond their vertex bounds. Degenerate points/lines and
partially covered boxes retain the original engine. Bounding coordinates follow
the same integer-to-float32 conversion.

The only warning exemptions are MSVC C4244/C4100 around the unchanged upstream
include: its intentional integer/byte and double/float conversions and unused
`eofill` parameter. Our adapter/batch code compiles under `/W4 /WX /fp:precise`.
No fast-math or AVX/FMA build switches are enabled.

Build with the existing MSVC/Windows SDK, into an explicit dedicated directory
beneath repository `_work`:

```
python native_shadow/build.py --out <owned-build-directory>
```

The builder copies the parent environment, modifies child settings only and
records compiler/source/DLL hashes plus User/Machine PATH values/types before
and after. It never installs tools or updates global environment settings.
`BUILD.json` is required by `bridge.Rasterizer`; mismatched source/DLL hashes,
Pillow version or ABI refuse loading. Build outputs belong outside this source
directory. The bridge performs no implicit build or fallback.

With child-only `SHADOW_BATCH_DLL` set to that explicit DLL, run `test_batch.py`.
Controls compare installed Pillow raw coverage and original CSH1 bytes, including
clipping, negative/subpixel coordinates, degenerates, duplicates/winding,
noncontiguous inputs, empty input, bounds and native output canaries.

The entry point is `bridge.BinaryUnion(width, height, Rasterizer(dll))`; pass
the unchanged encoder to `.packets(original_encode)`. Projection and packet
encoding remain external. This candidate is not wired into the frozen worker
or a production bank. Actual native group equality, CPU/memory measurements,
complete animation coverage and the full45-minute delivery budget remain
separate qualification gates; synthetic controls do not establish them.

The union owns six contiguous NumPy byte buffers with persistent PIL L read
views in `.cases`. Callers may read those views; external writes are unsupported.
Adds write only to the backing buffers through bounded `MaskOr`, which performs
bytewise in-place OR. Source and destination may be identical; different
overlapping ranges fail before any write. Binary0/255 masks make byte OR exactly
the original Lighter union. The C ABI is now`0x00010001`; the loader refuses the
previous DLL even though its raster entry has the same signature. Original
encoder reads and future adds retain the same views/buffers without detaching.
