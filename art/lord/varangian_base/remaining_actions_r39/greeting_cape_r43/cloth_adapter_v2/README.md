# R43 tailored front-gores trial

Cape only. The exact R42 capeless actor SHA starts6d442b4e; every body mesh,
material, rig, hand profile and action remains unchanged. The first R43 adapter
and c8924611 cape are preserved separately. The author has not approved either
new drape. Root owns all native launches and complete three-angle review media.

## Actual input and construction

`make_initial_fit.py` reads exact frozen arrays and actual saved phase0 surfaces.
It performs a monotone contraction of the two broad unsupported front gores in
the original planar restY coordinate. It fades to zero at the neckline and
reduces maximum front material depth from165mm to about34mm. It samples the
same existing fitted cloth embedding at those new intrinsic coordinates, then
fits collar5/43 to measured actual clasp points with8mm unsigned point clearance.
A compact radial adjustment applies the corresponding tangent-plane rest change.
There is no body edit or projection of recorded native playback.

The exact proposed artifact is bound by `TAILORED_INPUT.json`:

```text
D:/CodexArtWork/Lord_Greeting_Cape_R43/tailored_fit_r1/input.npz
SHA256 37ed6fb8c2fb1058f692dd1c60035234688b04c068186463ffb2344892355f51
```

Its `positions` are already world coordinates at the saved actor's phase0.
Its `rest_flat` is in the ORIGINAL R38 planar textile frame. The adapter stores
an explicitly normalized pattern with positions inverse-transformed by
`original_placement`; native preparation uses the exact world initial-fit
callback and transforms the planar rest ONCE. Never transform the already-world
fit positions a second time. Hard bound is inverse(actual spine0)*new world
target; the six released reference bounds remain unchanged.

The1413vertices/2629orientedtriangles,7887UV corners and material stay exact.
Only front-gore rest/initial fit and two hard bindings change. Two collar pins
remain active; six reference slots have zero weight. Exact attachment checks
cover5/43 only; all eight target errors remain visible as measurements.

## Root launch

Use the root's actual CASE/BODY_REVIEW hashes and a fresh owned case/action:

```text
python -B prepare_case.py --case D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r1 --root-case-sha256 <CASE SHA> --body-review D:/CodexArtWork/Lord_Greeting_Cape_R43/BODY_REVIEW.json --body-review-sha256 <BODY_REVIEW SHA> --action-id greeting_cape_r43_tailored
python -B dispatch.py --freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r1/FREEZE.json --stage prepare --resource-grant <root grant>
python -B dispatch.py --freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r1/FREEZE.json --stage solve --resource-grant <root grant>
python -B audit_dispatch.py --solve-freeze D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r1/dispatch_solve/SOLVE_FREEZE.json --out D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r1/saved_audit --resource-grant <root grant>
```

Preparation writes the normalized `TAILORED_PATTERN.npz` before freezing. Exact
derived bytes, rest, hard bound and source code are dependencies. All433 source
body phases, spine transforms and the captured static schema must still match
the existing R42 references. The full native2mm shell entry gate covers all34
equipped surfaces with no exemptions. Retain every partial failure and freeze.

Physics is the unchanged complete R40 quiet profile: quality16, bend.012,
self-distance.002, wind/noise/flow0. There are240 warmup steps,673 native samples
and433 selected action poses. The saved audit retains865 integer/linear-half
replay samples,433 body/self-contact phases and the original source/static gates.
Resource reserves,300s startup and600/1200s native work bounds remain unchanged.

## Proof limits and reproduction

Actual initial-fit checks found no planar inversions/collapsed triangles and zero
preliminary midsurface crossings against the exported34 phase0 surfaces. These
are NOT the Blender2mm shell or full-motion gate. Root's initial three-angle fit
render is separate from a new native solve or author acceptance.

Initial/rest area ratios have localized extrema0.591-2.688, despite1/50/99th
percentiles0.952/1.000/1.095; edge ratios0.728-1.036. These front-region distortions
can produce startup relaxation and must be judged in the real solve. The static
fit still has a rolled lip before physics. Do not claim an equilibrium or natural
drape from input geometry, numerical checks or a single view.

`check_offline.py` checks source imports, transformed stage compilation, the
existing completion-predicate regressions and synthetic attachment/clock rules;
it launches no Blender. It cannot prove native imports or contact quality.
Reproduction also requires the exact external assets/arrays named by the
descriptors. This is an action adapter, not a standalone asset archive.

Before altering a frozen recipe, preserve its source bytes and retire or fork
its case. Cross-runtime re-encoding/inverse-affine calculations may differ in
last bits between NumPy/LAPACK/zlib versions; same-host deterministic checks do
not establish equality with Blender. Never change frozen input hashes merely
to make a native run pass.
