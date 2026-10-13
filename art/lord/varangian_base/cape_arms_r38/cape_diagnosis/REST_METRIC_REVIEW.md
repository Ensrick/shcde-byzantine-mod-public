# R38 rest-metric supplement: reject a strained flattening

The root/media visual screen confirms the0.02 damping probe is not convincingly
softer. Its old diagnosis files and final receipt remain frozen. This separate
supplement investigates why a soft bending coefficient can still leave a broad,
sculpted-looking mantle. No new native solve or source edit was performed.

## Actual rest-key semantics

Blender4.4's mesh evaluation selects the requested rest shape key as
`CD_CLOTH_ORCO`; Cloth reads these coordinates into `xrest`. Structural rest
lengths and angular rest angles both derive from `xrest`. R37's builder creates
its rest key as an identical copy of the fitted3D mantle. Thus the curved
shoulder/neckline and sculpted lower folds supply both a preferred angular shape
and an intrinsically curved material metric. This is not a flat cut of fabric.

The angular coefficient0.006 is very small, so rest-angle memory alone is not
proved to dominate the visible shelf. The more substantial geometric constraint
is that a triangulated metric with nonzero interior angle defect cannot be
flattened while retaining every triangle edge length. Structural stiffness22
resists changing that metric. Reducing angular damping, or even bending
stiffness to zero, does not erase its intrinsic curvature. This explains a
plausible process failure; it is not a causal certification of every visible
feature. Pins and actual collision geometry also determine the drape.

Primary source trace:

- [Rest key selection](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/mesh_data_update.cc#L125)
- [Cloth rest-coordinate initialization](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc#L746)
- [Rest-angle calculation](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc#L937)
- [Structural and angular rest-spring construction](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc#L1606)

External `PRIMARY_REST_SEMANTICS.json` preserves complete public-source hashes
and bounded excerpts. The current builder's Basis/rest coordinates coincide;
this analysis has not instrumented native C++ spring state or validated an
alternate rest key in the solver.

## Actual developability measurements

Discrete Gaussian curvature is measured as2π minus the sum of triangle corner
angles at each interior vertex, using original triangle edge lengths.

| Region | Median absolute angle defect |p95|Maximum|
| --- | ---: | ---: | ---: |
| Upper mantle |0.101°|3.692°|58.224°|
| Shoulder/lower join |2.660°|6.569°|7.193°|
| Lower cape |0.000184°|0.702°|63.736°|

The largest upper defect is node440, row11/col33; the lower maximum is node2787,
row75/col12. These are metric facts, separate from angular fold curvature.
A folded flat sheet may have nonzero dihedral angles but zero intrinsic defect.

An optimistic interval bound on each triangle corner angle proves that a single
valid flat panel cannot preserve all edges even within±2%: three interior
vertices still have corner-sum intervals excluding2π. The strongest local
necessary edge-error lower bound is2.7524% around node2787. The bounds treat
corners independently, making them deliberately loose. Passing them does not
establish a globally valid flattening, and they do not prove a10% cap impossible.

## Bounded developed-pattern attempt: refused

`developability_analysis.py` uses an analytic sparse Jacobian and a positive-face
area barrier to minimize actual triangle-edge relative length errors in2D.
Row arclengths only initialize the nonlinear fit. Every actual triangle edge
enters the objective; this is not the rejected mean-row flattening substitution.
The directional analytic-Jacobian check error is2.40e-8. The fit stops at80
evaluations with its convergence flag false, so it is a local bounded attempt,
not the best possible pattern or a proof of the global optimum.

There are zero negative/zero planar faces, but six faces squeeze below5% of
original3D area. Minimum area ratio is2.339%. No boundary-overlap check was
performed, so zero local flips is not a self-overlap pass.

Two strain conventions must stay distinct:

| Descriptor |p95|p99|Maximum|
| --- | ---: | ---: | ---: |
| Flat rest length / fitted length minus1 |4.804%|8.363%|34.113%|
| Initial fitted length / flat rest length minus1 |4.768%|8.014%|25.436%|

The worst nape edge18→55 (rows0→1,col18) is10.215mm in the fitted source.
The longer planar rest edge would start the native candidate compressed25.436%,
not stretched34.113%. The largest positive initial stretch is19.187% on lower
edge3161→3199 (rows85→86). Upper-region initial absolute prestrain is7.328%
p95/12.173%p99, versus3.609%/6.156% for the lower region.

For this diagnostic, conservative proposed screening caps are2%p95,5%p99,
10%maximum initial edge strain, positive orientation and at least5% original
triangle area. This embedding fails four criteria. These are refusal criteria
for a speculative candidate, not measured fabric limits or an author's
requirement. Do not import `diagnostic_embedding.npz` as a production RestShape
or claim original material-metric preservation.

## Better construction boundary

A fresh analytic flat pattern should define the fabric first, with a neck
opening, short shoulder/front fastening flaps and a longer back panel. Avoid a
large full-circle poncho. Keep the accepted actor, fists, armor, original capes,
cloth PBR/team material and anatomical clasp/nape targets protected. Loose3D
starting placement and the flat rest pattern are separate arrays. Explicitly
report their initial strain; native warmup must drape the new fabric over the
actual corrected equipment, rather than bake the old shelf into material rest.

This is consistent with human-authored garment research. The SIGGRAPH2022
[Computational Pattern Making](https://igl.ethz.ch/projects/computational-patternmaking/)
work constructs textile panels, uses darts/seams and controls fabric strain
rather than assuming an arbitrary3D garment can flatten without distortion.
Its [project reference plate](https://igl.ethz.ch/projects/computational-patternmaking/2022-computational-patternmaking-teaser.jpeg)
is a published reference candidate; no local cloth-quality verdict is based on
it. The2024 [Inverse Garment and Pattern Modeling paper](https://arxiv.org/abs/2403.06841)
also optimizes2D patterns and simulation parameters to reproduce a target drape.
Neither paper implements or validates our Blender pipeline.

No new software was installed. Existing Python3.13/SciPy1.18.0 ran the offline
fit. The failed fit is retained as small diagnostic arrays, not a duplicated
native source or backup. The next independent `cape_pattern` construction is
proposed geometry only; shape, weight, contact, repetition and author's review
remain open.

Evidence:

- `developed_metric_v1/METRIC_DIAGNOSIS.json` and `diagnostic_embedding.npz`
  under `D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis`.
- `REST_METRIC_SUPPLEMENT.json` SHA256
  `c344b5662c4b966f08ae6ef9d57dca9aa4169275f308ea1921311e134a752dee`.
- `REST_REVIEW_FREEZE.json` binds this new supplement and its evidence. Original
  `FINAL_RECEIPT.json`, readers and prior notes remain byte-exact.
