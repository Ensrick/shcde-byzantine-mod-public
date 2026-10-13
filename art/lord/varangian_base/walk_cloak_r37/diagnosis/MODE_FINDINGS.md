# Broad cape-motion diagnosis and bounded fallback

This supplements the initial [read-only diagnosis](README.md). R36 remains
unchanged; the root's combined internal-damping trial remains a separate
ongoing native simulation. None of the findings below is visual acceptance.

## Actual motion has a coherent component

At R36 native 600–720, equal-vertex temporal variance of the spine-compensated
lower panel separates algebraically into a shared region-centroid translation
and point-relative motion. The centroid accounts for **80.5% of lower-panel
vertical variance** and **77.3% of hem vertical variance**. Its vertical
peak-to-peak travel is 58.9/62.6 mm. Corresponding fore/aft coherent fractions
are 35.2/50.2%. This supports the interpretation of broad bobbing, but does not
prove a rigid panel, identify a physical eigenmode or eliminate wind/contact
forcing. It is an analysis-only decomposition, never an edited motion asset.

`COHERENT_PANEL.json` SHA256
`3ecae0fdae70707bb433911bef1f6acdb1ff1923c4fbd3c3d74bdef92c2ca8b6`.

## Source mechanics

Blender 4.4 structural damping acts along a spring's direction using relative
endpoint velocity. A panel translating together has little of that relative
motion. Angular bending damping uses face-average velocities relative to the
shared edge, so coherent travel mainly engages folds/attachment hinges. Its
force function does not itself add the velocity Jacobian used by linear
spring damping. This is an implementation fact, not proof that current
coefficient 2 is unstable. The native modifier's default is angular bending;
the inspected builder does not override it.

Air drag applies a force opposing each vertex's root-space velocity and adds
its velocity Jacobian. Dispatch scales the air setting by 0.01. This directly
engages whole-panel travel. Gravity force scales with vertex mass, so increasing
mass does not increase free-fall acceleration. A mass increase also reduces
the acceleration from a fixed drag/force coefficient. These mechanics do not
make either proposed profile a calibrated real fabric.

Primary source:

- [Linear spring force, lines 1768–1812](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1768).
- [Angular relative motion and force, lines 1914–1945](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1914).
- [Per-vertex drag and gravity, lines 1384–1406](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1384).
- [Drag dispatch scaling, line 576](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L576).
- [Default angular bending, line 141](https://github.com/blender/blender/blob/v4.4.0/source/blender/makesdna/DNA_modifier_defaults.h#L141).

Exact public source hashes and bounded excerpts are in the external evidence
bank's `PRIMARY_MODE_DETAILS.json`; earlier guessed solver URLs returning 404
are historical failed discovery, superseded by these correct source paths.

## Provisional running-trial feedback

The running checkpoint is read into memory only if its before-read, in-memory
and after-read SHA256 agree. Actual recorded arrays and oriented triangles are
checked against the frozen profile; pin bindings match exactly. A read that
collided with a zero-length checkpoint rewrite was refused. The next independent
stable read succeeded. No raw file is copied or changed.

At checkpoint 180, complete actual 0–120 comparison includes initial settling:

- Hem median vertical peak-to-peak: R36 67.2 mm; R37 116.9 mm.
- Hem median fore/aft: R36 96.6 mm; R37 140.2 mm.
- Detrended vertical: R36 60.8 mm; R37 58.9 mm.
- Detrended fore/aft: R36 87.7 mm; R37 139.3 mm.

At checkpoint 330, complete actual 120–240 comparison:

- Hem median vertical: R36 69.3 mm; R37 152.0 mm.
- Hem median fore/aft: R36 96.9 mm; R37 142.0 mm.
- Lower-panel median vertical: R36 59.3 mm; R37 149.5 mm.

These do **not** show improvement yet, but they are early/transient phases.
They cannot establish the final settled drape, saved geometry, contacts,
repetition, protected static inventory or author verdict. Later exact complete
cycles, especially 240–360 and subsequent cycles, must be inspected separately.
Root's ongoing trial is untouched.

At the stable checkpoint 390, complete actual 240–360 is quantitatively worse:

- Lower-panel vertical: R36 60.3 mm; R37 134.1 mm (2.22×).
- Hem vertical: R36 64.4 mm; R37 140.7 mm (2.18×).
- Hem fore/aft: R36 82.8 mm; R37 188.8 mm (2.28×, including large drift).
- Analysis-only detrended lower/hem vertical remains 1.41×/1.28× baseline.
- Shoulder vertical p95 speed/acceleration are 1.97×/2.59× baseline.
- The separate wrap grows to 369.006 mm maximum versus R36's 116.454 mm.

This is enough evidence to retain the combined stronger-damping profile as a
failed control for the current requirement, rather than promote it or spend
saved/contact/media effort on it. It does not identify which changed damping
term caused the poorer motion. The root owns any termination or subsequent
native dispatch; this diagnostic task has not controlled either job.

External provisional receipts:

- `provisional/PROVISIONAL_FRAME_0180.json`: SHA256 `23bd3c7f8266fbcb9e3006df56330f813772e68edf8a58fc9751048e3c1dc570`.
- `provisional/PROVISIONAL_FRAME_0330.json`: SHA256 `49d065a7041c02cad4e2771869c74f7aaad0501d1583b55fe7955b9b4d6c5823`.
- `provisional/PROVISIONAL_FRAME_0390.json`: SHA256 `602eb52a70388ee4f2a5c6cc5228babaf30c3b2b166bf0b0be80503143848216`.

## If late internal damping still fails

A **baseline air-damping 1→1.25-only** trial is the more direct causal probe for
this coherent mode than aggregate mass ×1.5. Keep baseline structural/bending
damping 3/0.1, mass 2.6825, stiffness 22/0.006, original headwind 2 and all rest,
pins, topology/collision settings. This is a restrained experiment, not a
promised fix. Reject any new curling, sticky shoulder drape or contact failure.

The R85 Icon Bearer history warns against indiscriminate air-drag changes on
very small vertex masses, but also records bending/contact failures that
persisted after drag was reduced. It does not prove every small drag increase
fails. Do not use air 4/10/12 or a whole Cotton preset as an assumed remedy.
Mass ×1.5 remains an independent possible wind/inertia probe, but it can also
reduce drag relative to inertia and will not dissipate bulk movement directly.
Do not combine both fallbacks if the goal is identifying which mechanism helps.

## Frozen final comparison consumer

`compare_native_candidate.py` SHA256
`944262a30eeb3facb154f631891eec68297ce19b9ef97a0f3883e43f19d0b0e8`.
This final v3 additionally recomputes the actual recorded triangle-array hash,
so matching stored triangle-label strings alone is insufficient. It checks the
exact R36 binding file signature as well as candidate binding arrays. All
actual samples, post-warmup samples, selected true cycle and separate boundary
seams are reported. No more edits are planned to this consumer or its frozen
`measure_bounce.py` helper.

Self-test v3 reproduces the rejected R36 baseline exactly:
`COMPARISON_SELF_TEST_v3.json` SHA256
`ccffc1780b6d97c53ded391fde2dd33ca9e25ff521da6ff32b784609d8b30abb`.
The earlier v1/v2 receipts remain historical tests. A deliberately incorrect
raw signature is refused before output. No native or Blender job is run by
either this comparison consumer or the running-checkpoint reader.
