Current production selection and measured verdict are in [RESULTS.md](RESULTS.md). The cache-only adapter is selected; the one-group prototype below is preserved experimental work.

# Bounded Cataphract export candidate

This separate candidate retains the frozen `826179ba507e59334417179da7214797dd2d8a75`
producer, source scenes, completed banks and queued export. It is not installed,
pixel-qualified or approved for full continuation. No GPU launch belongs to this
module. Root owns the finite pilot, comparisons, resource observation and any
later continuation decision.

`capture.py` exposes `LowMemoryCapture` with the original constructor and
`snapshot`, `batch` and `verify` interfaces. Additional methods are
`prepare_group(keys)`, `release_group()` and `diagnostics()`.
Load this file under a unique `importlib` module name: the frozen implementation
already uses the name `capture` and must retain that name.

The candidate returns the exact original image-hash and image-deduplication
results, then frees only clean packed FILE-image decoded buffers during scoped
construction and source-close reads. Dirty, generated, unpacked and unknown
images are excluded. Functions are restored in `finally`, including failures.
This is broader than the previously qualified unused-image-only buffer policy:
an image used by a later shader may reload. No source pixels, packed bytes,
image datablocks, source graphs or editable files are changed, but actual fresh
packet/composite comparisons remain mandatory before claiming equivalent output.

Each pose still uses the original evaluated meshes, hands, materials and shader
coordinate values. Only one ordered component group owns temporary tile objects,
material/mesh copies, linked light copies and collections. It releases that
derived group before building the next. Original source and base-render materials
are retained. The original `TiledCapture.batch` still performs all rendering,
cropping, fields and packet encoding without a copied replacement implementation.

For each phase, Root should iterate each original group (14, 30, 30), then all
eight facings of that group. Each component writer retains slot `phase*8+face`;
the six original shadow streams remain separate and unchanged. This yields three
group builds per phase, rather than changing groups 24 times in face-first order.
All 74 component cases and six real shadows remain covered. No phase, direction,
appearance, source quality, sample count, opacity, depth or team-color field is cut.

Pure-Python controls cover scope restoration and error propagation, cache safety
exclusions, original return values, group ordering, reuse across facings, bounded
residency and cleanup after failed construction. They do not validate Blender
ownership, lighting, pixels, source guards, packet equality, RAM or render time.
Root's native pilot must establish those boundaries and retain baseline provenance.
Full continuation may use this policy only after that review, with explicit
versioned execution provenance and byte-verified retained phase prefixes.
