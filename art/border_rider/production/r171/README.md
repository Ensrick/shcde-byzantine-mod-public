# Border Rider export timings, December 9, 2026

The full frozen plan calls Blender's still renderer 302,192 times. It then
finishes and packs the output in separate processes. The old approach is too
expensive for a unit that needs all 29 actions, eight facings, independent horse
and rider playback, six horse coats, and seven shield patterns.

[xCara's dervish showcase](https://discord.com/channels/1560361902520139846/1579487193465098351/1579487193465098351)
shows a single infantry model, eight facings, team color masks and shadows.
The author shared an animation montage and an in-game screenshot. The post
does not expose the Blender script, render settings, frame totals or timed
export. Our complete cavalry workload includes data the showcase does not
describe. Its published result is a useful reference for what to measure.

## Where the time goes

| Stage | Measured on `moving_aim_1`, 64 phases × 8 facings |
|---|---:|
| Two beauty passes | 232.5 s, including initial geometry and shadow export |
| Two team mask passes | 239.0 s |
| Extra red/blue layer-validation pass | 294.4 s, separate process |
| Base finishing and packing | 114.1 s, separate processes |

The two beauty passes were 129.1 seconds in Blender's own render/save rows.
The difference includes phase evaluation, projected geometry serialization,
calls outside Blender's per-image timer, and other producer overhead. Reported
PNG saves accounted for 7.3 seconds of the beauty passes. The logs record about
41 seconds from the first sampling timestamp to render completion across both
beauty passes. Cycling through individual renders, synchronizing the scene,
and preparing geometry account for more time than light sampling. The nominal
one-sample ID passes took longer than the two 64-sample beauty passes here.
Cutting the beauty sample count alone leaves most of this cost in place.

The full plan makes 13,736 phase/facing pairs. Each pair accounts for two
beauties, two team IDs and a semantic validation render for the baseline,
five new horse beauties, and six shield beauties with six shield team IDs.
Extrapolating the observed base rates gives roughly 14.7 hours just for those
variant renders under the old strategy. Actual variant times remain unmeasured.
Exact PNG file-hash deduplication found no reuse among the 6,144 existing pairs
within each pass. This does not rule out reuse by verified scene inputs.

The queue also hashes all 2.36 GB of frozen action scenes before each stage,
even a finish or pack stage that reads only saved sprites. A fresh full run
would launch 754 stages and feed at least 1.78 TB of scene bytes through SHA-256
on that path. This is a count of bytes read by the hash function, not measured
disk traffic. It excludes the additional common recipe and donor checks.

## What now runs faster

`coat_finish.py` builds a compact archive containing one projected shadow alpha
plane per frame. The coat packer verifies a native coat render against the base
receipt and uses the same shadow and existing team mask for each coat. It puts
the original-sized sprites directly into the verified atlas layout and reads
back every crop. It avoids a separate finished-PNG tree for each coat and
preserves silhouettes, mask pixels, pivots, and original table bytes.

On the 512 real source frames of `moving_aim_1`, the shadow archive took 56.1
seconds to build and occupied 1.27 MB. Readback produced 512 byte-exact decoded
RGBA sprites and 1,024 exact color/mask atlas crops. Against the old production
finisher, using the exact same full-action fixture, the per-coat finish and
pack fell from 149.9 seconds to 5.1 seconds after the archive was built. Both
decoded atlas pages and the frame table matched. For five coat passes of this
size, charging the one-time shadow build as well gives about 82 seconds versus
750 seconds of old finishing and packing at these measured rates.

The fixture uses the real raw/finished base, with one deliberately changed RGB
pixel to exercise the changed-coat gate. It measures the path from rendered
input to atlas. Each future coat still needs the actual approved 3D material
render. The R171 atlas receipt is kept separate from the frozen R166 packager
until it has been qualified on that input.

Run the read-only profiler and benchmark on this checkout with the existing
Python, Pillow, and NumPy. `coat_finish.py moving_aim_1` creates the archive
once. Keep it until all its coat consumers finish, or regenerate it from the
verified source receipt. Use its printed SHA-256 with the verifier.

```powershell
python -B art/border_rider/production/r171/profile_export.py
python -B art/border_rider/production/r171/benchmark_shadows.py standing_aim_3
python -B art/border_rider/production/r171/coat_finish.py moving_aim_1
python -B art/border_rider/production/r171/verify_shadow_archive.py moving_aim_1 <archive-sha256> --pack-fixture --compare-legacy
```

## Render changes to measure next

The smallest render-side candidate combines the lower layer's team ID and
independent class evidence in one native output. Red remains the original
team mask. Green and blue record upper and lower geometry. The frozen layer
recipe checks camera visibility after rendering and the numeric verifier
checks all eight facings against actual earlier masks and anchors. Acceptance
requires equivalent team selection and alpha and zero upper contamination of
the lower layer. This can remove an extra native render and its output per
base view, with no effect on the saved beauty. `combined_id_probe.py --validate`
compiles the patch. Its native pixel and timing comparison is pending.

For the larger reduction, a comparable timed run needs to measure a fast
lighting renderer or a single render invocation for multiple reusable views
against the current appearance at native sprite scale. Keep alpha and masks
exact across variant banks. Any different lighting, transparency, equipment
edges or team tint require review in motion. The existing Cataphract tests
found that simply switching to default Eevee changed appearance, and cold
shader compilation was slower. They also rejected transferring one coat's
lighting to another. A new Border Rider comparison needs to show how a faster
route handles the actual two-layer pose and approved materials.

Move exhaustive source verification to the beginning and end of a resumed
run. At an action stage, verify the exact approved source and the inputs that
stage consumes. Batch multiple appearances of one action only after proving
material restoration and measuring process memory. Use in-memory class counts
and streamed output where the results can be compared against existing native
art. These changes address distinct measured costs.

The timings here do not establish minutes for a full fresh unit. The native
comparison was deferred while other Blender jobs were active and physical
headroom fell below the existing export threshold. The separate Cataphract
resource hold remains in effect. The Border Rider still has 11 fully certified
base actions, one extra packed action awaiting semantic proof, and zero changed
coat/shield layers rendered. The game install was untouched.
