# G79 holding-contact extraction failure

G79 stopped with native/caller exit 1 after all 283 source-fit observations and
14 actual keyed samples, ending at frame 6.5. No greeting scene was saved.
The approved model, original fists, neutral wrists, limits and source files were
not changed. The failed source freeze, logs, checkpoints and partial arrays are
retained under `D:/CodexArtWork/Lord_Greeting_R41/actor_inputs_r1`,
`actor_run_r1`, and `actor_r1`.

## Reproduced cause

Mace triangle 9431 and genuine **left-hand** triangle 1567 intersect in a
noncoplanar segment 72.788683 nm long in the recorded world coordinates.
The original `points()` helper merges points less than 100 nm apart. It therefore
returns a single point; the unchanged grip classifier requires a nondegenerate
segment longer than 1 nm and correctly refuses that incomplete input.

Independent signed-plane/common-line and exact-rational calculations agree.
Both segment endpoints are inside the existing 35 mm shaft cylinder and original
axial band. The determinants are well above the helper's existing cutoff; this
failure concerns endpoint merging. This does not establish visible penetration
or general robustness of all triangle tests.

The first V2 proposal changed duplicate merging from 100 nm to 0.1 nm. It passed
the original tests and actual fixture, but an independent extraction control
found a new false exemption: the existing inclusive barycentric tolerance can
produce two pseudo-endpoints for strictly disjoint triangles 2 nm apart. V2 is
**rejected offline** and was never launched. Its bytes and negative fixture are
preserved; passing the old tests was insufficient.

The revised V3 proposal keeps original extraction for normal outputs. Only an
original one-point result gets an exact-rational noncoplanar plane-cut/interval
intersection check on the actual stored coordinates. A strictly positive overlap
may supply two endpoints; point, coplanar, degenerate, disjoint or unproved cases
retain refusal. Genuine-hand typing, shaft typing, cylinder, axial band and the
nondegenerate minimum remain unchanged. Do not change shared historical helpers
or move the animation to hide the validator defect.

## Evidence and remaining checks

- `actor_r1/contact_diagnosis_r1/GEOMETRY_DIAGNOSIS.json`:
  `006cc132b6af1029a907c7bda513aa1b6435c8f1e85bcdca2a556e485aa3608b`.
- Its independent exact classification:
  `b334c0accfe618f0f486bdc7b9b80ed8244e7ed4e4a1eb0f056942824df056ce`.
- `contact_regression_r2/RESULT.json`:
  `1d295da0f791cecc1430da195fd43e8db3a7fc2e8e40707f32eb4df754df6090`.
  Actual old extraction returns one point and fails; the proposed extraction
  preserves two endpoints and passes the unchanged classifier. Fifteen actual
  and negative fixture cases pass. This is an offline regression, not a complete
  greeting, native or visual pass.
- Separate left bracer/torso and bracer/waist intersections in some source-fit
  poses need actual rendered inspection. They are not explained away by the
  nanometer holding-contact defect.

Before promotion: review the exact sibling code, rerun the actual native keyed
domain, inspect the complete action and recovery, freshly simulate/audit the
cloak, and obtain the author's multiview verdict. Native timing, sprites and
game installation remain outside this round.

General reference: [Shewchuk's robust geometry predicates](https://www.cs.cmu.edu/~quake/robust.html)
explains numerical robustness in geometric decisions. The local diagnosis above
uses the recorded triangles; it does not claim to implement that library.
