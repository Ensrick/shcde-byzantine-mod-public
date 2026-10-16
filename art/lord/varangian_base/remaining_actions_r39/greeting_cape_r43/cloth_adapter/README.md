# R43 cape-only collar release trial

This adapter leaves the saved R42 body unchanged. The author requested a cape
that rests naturally over the shoulders, with the same body animation and a
new three-angle preview. Root's `../CASE.json` is the scope authority; the old
R42 cape/movie and all their receipts remain intact and visually unaccepted.

The first trial changes two relationships only:

- Keep two firm front collar fastenings, vertices5/43, approximately50.3mm apart.
  Release the other six original fastenings6/23/24/25/26/42 entirely. Eight
  reference target slots remain for measurement; only two are active bindings.
- Start from the **verbatim actual R42 raw native120/sourcephase0 cloth** and
  let it settle under gravity for240 native frames before the unchanged0..432
  greeting. No vertex projection, inflation, surface smoothing or body edits.

The original1413vertices/2629orientedtriangles, planar textile rest, UV corners,
team material,34 equipped colliders and complete R40 quiet cloth profile remain
unchanged. Quality16, bend.012, self-distance.002, wind/noise/flow0. The existing
shoulder/body collision surfaces support the cloth; there is no new shoulder
rig, artificial support row or clavicle algebra. Geometry/drape is reviewed
before considering a damping change.

## Root interface

Run with project Python and NumPy, from this folder or use absolute script paths.
Only the root may launch the native children. First hash root's actualCASE.json:

```text
python -B prepare_case.py --case D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_r1 --root-case-sha256 <actual CASE.json SHA> --body-review D:/CodexArtWork/Lord_Greeting_Cape_R43/BODY_REVIEW.json --body-review-sha256 <actual BODY_REVIEW SHA> --action-id greeting_cape_r43
python -B dispatch.py --freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_r1/FREEZE.json --stage prepare --resource-grant <root grant>
python -B dispatch.py --freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_r1/FREEZE.json --stage solve --resource-grant <root grant>
python -B audit_dispatch.py --solve-freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_r1/dispatch_solve/SOLVE_FREEZE.json --out D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_r1/saved_audit --resource-grant <root grant>
```

Fresh case/action paths are mandatory. `R42_REFERENCE.json` binds the actual
R42 body manifest, binding, prepared433phase hashes/transforms, compact static
signature, raw cape/solve and scoped saved-audit receipt. These are immutable
source references. A previous contact pass does not clear this new trial.

Preparation recaptures actual sourcebody phases through the original read-only
loop, then **requires every phase hash, rig/visible inventory, spine transform
and the complete previously captured static schema to equal the R42 reference**.
It also performs a fresh complete2mm shell/34collider entry contact gate on the
new initial placement. Original raw body/source bytes and all action/hand/native
guards remain protected; no source scene is saved during preparation.

Native simulation uses673 actual steps0..672, selecting240..672 for433 saved
poses. All673 equipped-body phase hashes and binding transforms are checked
against the prepared reference. Actual pin-group weights are read back as
`[1,0,0,0,0,0,0,1]`. Only hard5/43 require<0.1mm target error. Released-reference
drift is measured and has **no fixed-goal pass criterion**.

`COLLAR_SETTLE_READBACK.json` records actual selection-time step maximum/RMS and
all eight reference displacements. Its hash is bound by the native result and
completion gate. Four seconds is a bounded warmup, not a claim of equilibrium.
The old R42 staticactor119->120 step was1.737mmmax/.617mmRMS, so visually quiet
startup and ongoing collar behavior still need direct review.

The one reopened saved audit retains865 integer/linear-half replay comparisons,
433 integer body/full2mm shell contacts and433 nonadjacent self-contact checks.
All original sourcebody hashes/static comparisons remain. The renamed
`hard_pin_max_error_m` explicitly covers only5/43; each frame also reports all
eight errors and released-reference maximum. No neck/pin/body contact exemptions
or tolerated crossing pairs are added. The R48 core-dispatch import fix remains.

## Resources, readiness and visual limits

Original retained-handle monitors:6GiB entry held15s, fresh6GiB immediately before
Popen,300s startup gate,2GiB live reserve, twoCPU/BelowNormal/no window,1500s child
bound. Native preparation600s and solve/audit1200s work bounds are unchanged.
Partial failures remain durable; do not silently extend deadlines. Estimate
300-400MiB for this new cloth-only trial/sample/checkpoint/audit, excluding root
body/media. Existing launchers require6GiB free disk.

Source/compile/math checks cannot prove Blender imports, entry clearance,
native resource completion, natural drape or author acceptance. Any native
failure/ugly drape needs its actual preserved result before a new narrow trial.
There may be collar backslip or pointed lapels with two front anchors; do not
preemptively add support constraints without seeing the actual result.

After actual saved audit, root can reuse the unchanged R42 renderer/hand profile,
new actual candidate SHA and new cape object name, for complete front/rear/side
movies. Inspect shoulder rest, palms-up, right address, recovery and startup.
No native run, model edit, body action change, sprite export, installation or
author approval is implied by this source preparation.
