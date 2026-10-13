# R38 discrete cape diagnostic

This is a read-only renderer of actual recorded native samples, not a new cape
simulation, body correction or shipping asset. Root owns the physical probe.
Its sole coefficient change is bending damping 0.1 to 0.02. Media task compares
R37 and R38 at the same first-cycle clock and initial fitted rest.

Current result: eight 640 x 720 PNGs at actual native 120 and 180, actor scene
240 and 300, rear and right side. The two lossless comparison sheets put R37
above R38. Actual source PNG pixels are copied without scaling or warping.

The broad flat central back, upper shoulder shelf and raised front neckline
persist. Lower-hem wrinkles differ, but these two phases do not show a convincing
softness improvement. Do not promote this probe or describe it as fixed. A
still cannot establish bounce or natural cloth motion. No MP4 or Downloads
export was made. Root was advised to stop this coefficient branch at eight
images instead of expanding to the initially allowed sixteen.

## Authority and checks

`RESULTS.json` binds the exact source, raw arrays, fitted input, freeze and PNG
receipts. The output bank is
`D:/CodexArtWork/Lord_Cape_Arms_R38/probe_media`.

- Approved R34 scene remains immutable. No source scene or native save occurred.
- R37 has 961 actual samples; the separate R38 short probe has 241.
- All 241 corresponding eight-pin samples and initial raw rest are bit exact.
- Both use the same actual 6,264 oriented triangle array and fixed input faces.
- The render mesh receives each actual raw sample directly, within float32
  storage tolerance below 0.1 micrometre, then fixed triangulation and the
  unchanged 2 mm shell. No animation interpolation, filtering or synthetic close.
- Fitted UVs, original source wool nodes and production lighting are inherited.
  Cloth tint is a private clone. Original fixed purple/gold material slots are
  checked throughout rendering.
- PNG source, camera, scene phase, dimensions, sample count, hashes and finite
  nonblack pixels are checked and recorded. Both comparison sheets were inspected
  along with all eight originals.
- Source/native bytes and all frozen dependency manifests rechecked unchanged.

Contacts, continuous motion, loop closure, complete animation, other actions,
sprites, runtime, installation and author acceptance remain unverified here.
Arm clipping is a separate sibling investigation; these cape stills do not
claim to diagnose or correct it.

## Read-only reproduction

Use headless Blender 4.4 with the approved R34 file and `render_probe_v4.py`.
The full permitted phase contract is 120, 150, 180 and 210; only 120 and 180
were rendered after inspection found no convincing gain. Existing PNGs are
accepted only through their immutable matching receipts. An unreceipted PNG
causes refusal rather than overwrite. Use `compose_probe.py --frames 120 180`
only in a new explicit output phase tag; prior sheets are never overwritten.

Three startup refusals are retained as immutable V1/V2/V3 recipes, freeze
manifests and failure records. No PNG or scene save preceded them. V4 fixes
helper sibling imports, distinguishes bare native triangle hashes from the
schema-prefixed checker's hashes, and restores source DATA material ownership
after the inherited team-tint helper, before applying the private wool clone.
None weakens the oriented connectivity or protected material checks.

Future media consumers should reuse these explicit contracts in one preflight
before GPU work: source and sibling imports, each hash's serialization scheme,
actual topology, raw clock and pin identities, source material slot ownership,
private-clone ownership, fixed body colors, runtime and PNG provenance. Passing
these checks only establishes faithful rendering; naturality requires pixels
and the author's verdict.
