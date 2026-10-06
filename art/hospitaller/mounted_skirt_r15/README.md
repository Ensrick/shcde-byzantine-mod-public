# R15: Seated Tabard Correction

State: **PROPOSED**. R14's ballooned skirt is rejected by the author. New static
review only; no generator, animation bake, game launch, sprite export or install.

## Method And Scope

R14 wrapped the standing tabard/mail around a broad oval. That cleared the legs
but changed the garment into a wide bell and omitted the lance from the skirt
audit. Its baseline had 50 tabard/lance, 46 mail/lance and 107 leg/lance crossings.
The checks now include those actual, nonempty surfaces. Numeric thigh clearance
does not establish a convincing drape.

R15 uses the seated leg samples to define a narrower height-dependent profile,
with a flatter front over the bent thighs, a closer back and the original waist
transition. Geometry below the waist is fitted in evaluated space and inverted
through its unchanged native skinning. Topology, UVs, weights, glove exclusions,
materials and all non-skirt bind vertices remain unchanged. A localized 3 mm mail
patch clears the last ten left-thigh triangle pairs without broadening the outer
cloth. The hem height is unchanged. Width falls from 1.129 m to 0.872 m.

The lance butt already passed through the right leg, making a cloth-only solution
insufficient. A 15-degree axial carry roll transports the forearm, hand and lance
together. Upper arm, elbow/wrist positions, wrist bend and original fingers are
preserved. No other pose bone changes. Horse, barding, heater, mantle, cape and
all other source mesh geometry remain protected.

The original purchased rider tabard provides retained authored geometry/materials;
the inflated AI fit is a rejected checkpoint, not a quality benchmark. Workbench
doctor succeeds; current Hospitaller routes and installed Riding searches remain
empty. No foot motion is represented as a riding reference or a new gait.

## Checks And Limitations

`check.py` uses evaluated geometry and segment/triangle narrow-phase crossings,
not overlapping bounding boxes. The saved candidate has zero selected leg/tabard,
leg/mail, mail/tabard, lance/leg, lance/garment, garment/heater and garment/cape
crossings. It also rechecks the rolled right arm and hand against mantle/cape.
The source's 45 upper mail/tunic junction crossings, centered at 1.522-1.524 m,
remain at the protected waist transition. They are recorded as unresolved inherited
contacts, not silently excluded from a whole-outfit pass.

`verify.py` compares every retained source raw mesh, all rest matrices/scales and
pose bases except the declared right forearm. The derived body's topology, UVs,
weights and corner attributes are exact; 1,639 non-skirt/upper-waist vertices are
exact. All 108 appearance combinations survive reopening, with heater supports
hidden for other shields. The original right-palm calibration remains on the
actual lance axis, and hand/forearm bone axes remain aligned. This is not a
per-finger grip enclosure or clinical joint-range certification.

Author views reuse the R14 Cycles renderer: inherited lights, Standard/None,
exposure zero, 32 CPU samples and the exact native red/blue formula. The same
cameras compare before/after. Separate 1x and nearest 4x native-density sheets
retain original pixels. Full drape, volume containment, coplanar contact, garment
self-intersections, dynamic cloth and mounted movement remain unqualified.

Purchased rider private-use and Kenchoo horse noncommercial restrictions remain
inherited. Packed scenes and author media stay private; no redistribution license
is implied. No new source asset or AI image is acquired in this round.

## Reproduce

Headless Blender 5.2: `build.py -- SOURCE FRESH_FOLDER`, then
`check.py -- CANDIDATE FRESH_REPORT` and
`verify.py -- SOURCE CANDIDATE FRESH_REPORT`. Use R14 `render.py` with `review`
and `native` into distinct fresh folders. `compose.py` takes candidate folder,
R14 baseline folder, native palette JSON, fresh output folder and font.
`manifest.py` hashes those inputs and reports all fifteen gates honestly.
