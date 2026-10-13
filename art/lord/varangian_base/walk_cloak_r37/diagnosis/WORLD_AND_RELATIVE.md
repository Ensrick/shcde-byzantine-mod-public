# Do not judge cloth weight from body-relative travel alone

The initial diagnosis correctly isolates cloth motion relative to the protected
torso, but perceived heaviness also requires actual **world-space** travel and
the unchanged body's forcing. More inertia can increase relative lag while
slowing visible movement. Neither coordinate frame alone certifies natural
drape. This supplement was added at the root reviewer's request without editing
the frozen final consumer or its original measurement helper.

`measure_world_checkpoint.py` is a fresh analysis-only supplement. It validates
explicit native profile/signature, source/input, original binding arrays,
actual oriented triangles and a byte-stable before/in-memory/after snapshot.
It measures vertical material-point and region-centroid peak-to-peak travel,
interior speed/acceleration and net drift on each actual completed cycle. The
unchanged original eight pin targets and `spine_03` origin use the same world
space and phase clock. No raw copy, output filtering, motion edit or native job.

## Body forcing in the approved source

Every 120-interval cycle has **79.158 mm spine-origin vertical travel** and
**79.202 mm pin-centroid travel**. The mean pin point excursion is 82.145 mm
because torso rotation also moves each sewn location. These are protected R34
inputs, not a reason to silently change the accepted walk during this task.

## Air-only 1.5: actual 240–360 world result

| Hem descriptor | Exact R36 | Air-only1.5 |
| --- | ---: | ---: |
| Median point vertical excursion | 96.8 mm | 119.3 mm |
| Centroid vertical excursion | 93.9 mm | 117.9 mm |
| Point p95 vertical speed | 0.3358 m/s | 0.2754 m/s |
| Centroid p95 vertical speed | 0.3261 m/s | 0.2522 m/s |
| Point p95 vertical acceleration | 3.4019 m/s² | 3.8822 m/s² |
| Centroid p95 vertical acceleration | 3.1351 m/s² | 2.7588 m/s² |
| Centroid vertical net drift | 21.1 mm | 80.8 mm |

This shows slower world travel but more excursion/drift and mixed acceleration.
The matching torso-relative hem excursion is 136.3 mm versus64.4 mm; that
larger relative ratio must not be mistaken for the world ratio. The input is
still transient. Subsequent actual cycles and full video are necessary before
a weight/appearance verdict. Boundary repetition remains separately open.

World receipt:
`D:/CodexArtWork/Lord_Cloak_Weight_R37/diagnosis_v1/provisional_air_world/WORLD_FRAME_0390.json`,
SHA256 `7fae110e93662206a431ca9f781b6190d498b5520ba0d8d63dadd47da259fb56`.

Matching relative receipt at stable420:
`provisional_air/PROVISIONAL_FRAME_0420.json`,
SHA256 `353c49d827659738b71801626d2bb238957f2e41843b6585376ed046ae786c09`.
The actual earlier240–360 samples are unchanged as later checkpoints append.

## Rejected internal-damping control: world confirms poorer motion

The stopped strong-damping checkpoint ultimately contains actual frame420; it
advanced from390 while the root stopped its owned job. Preserve the earlier390
receipt as collected, rather than rewriting its snapshot boundary.

At actual240–360, strong damping's world hem median excursion is **150.7 mm**
versus96.8 mm baseline, world p95 vertical speed rises23%, and point acceleration
rises2.39×. This independently supports rejecting that control; its failure is
not merely a relative-lag false positive.

Stopped-control world receipt:
`provisional_damped_world/WORLD_FRAME_0420.json`, SHA256
`cfad9939c8582366645e76806f0b8c7cd673b551d8d467b3020a19810db591c7`.

## Repeatable review rule

Keep the protected actor clock and pin motion explicit. Report matched actual
world and body-relative cloth cycles, with boundary seams kept out of interior
derivatives. Separate shared translation, material-point motion, drift and
source forcing. Numerical reduction of one descriptor is evidence for a
particular measurement, not proof of heavy cloth. The actual complete visual
comparison and author's verdict still decide the visible correction.
