# R96 offline export guard

The initial inventory assumed every material had nodes; a source non-node
material rejected the read-only inspection before an inventory was saved.
The failed helper/log are preserved under `_work`; the helper now explicitly
reads diffuse color for non-node materials. No native file was changed.

The first walk exporter tried turning the original live hierarchy as a whole.
The actual vertex preservation check failed at phase 0/facing 0 with maximum
6.284 mm drift. It stopped before any beauty or mask image was rendered. Original
scene hash 154b09929f7dfc724ac8083ad03e8ad60ff185a8ac02fd08c2ed38a77b3353fe
remains unchanged. The failed exporter and log are frozen under `_work`.

Contract: every facing must be exactly a rigid turn of the approved evaluated
native pose, including world-space cloth caches; no rescaled equipment, pose,
texture/UV change or new simulation. Light direction stays fixed in world space.
The pipeline reopens the pinned source, evaluates its original pose, freezes its
evaluated meshes with complete UV/face attributes, then turns those static render
copies. Original modifiers/constraints cannot reevaluate under a facing turn.
Source animation, geometry, shaders and file bytes are preserved on disk.

`facing_regression.py` reproduces the failed native hierarchy route and compares
the snapshot route at four phases/all eight facings/all visible surfaces. The
actual exporter checks every sampled walking facing too; it refuses outside a
4-micrometer numerical tolerance, clipped canvas bounds or changed shadow
topology. Finite sampled geometric equality does not establish all variants,
mask appearance, gameplay timing or in-game acceptance. Self-review only.
No installed bytes or game log exist for this offline incident; nothing was
deployed. Complete sprite/mask/shadow review and future game QA remain open.

The snapshot exporter next stopped before any beauty/mask render because it
assumed the triangle indices stay identical throughout deformation. Blender
can change the diagonal used to tessellate a quad as its pose changes. The
existing production finisher supports per-frame triangle buffers. Failed script,
logs and partial shadow files were preserved under `_work/failed_topology_raw`;
the next candidate writes to separate `raw_v2`. It stores the exact evaluated
triangle buffer by hash for each shadow sample. This does not relax vertex/facing
equality or canvas guards, alter source polygons or reconstruct shadow geometry.

Read-only carrier audit found the pilot's raw labels were face-major, whereas
the measured native Knight walk formula is `phase * 8 + facing`. The original
renderer and raw manifest remain preserved as evidence. The finisher reproduces
252 mismatches across 256 labels, then normalizes only its finished metadata to
two bijective 0..127 primary/x sets. Pixels, native source and raw receipts are
unchanged. These remain offline candidate labels, not an installed bank. The
existing runtime also carries four horse coats and no scale/shield appearance
axes; its older tables do not establish the newer variants are integrated.

An inline PowerShell/Python command intended to split the read-only timing
recipe failed at shell quoting/Python parsing before executing its file-copy
operations. No source model, receipt, or recipe changed in that command. The
combined timing recipe remained intact; a saved Python helper performs the
split instead, with separate basis and surface-probe output paths.

The first private-index commit helper refused a JSON evidence replacement:
whole-document value matching was not unique. An initial escaped-representation
hypothesis was insufficient: decoded matching reproduced three identical evidence
values belonging to different rows. Both refused attempts stopped before updating HEAD and before
changing the real index/shared ledger rows. The failed helper and private index
are preserved; the prior verified archive also retains that original recipe.
Correction scans actual JSON object boundaries outside quoted strings and selects
the four exact U-CAT IDs before locating their properties with the JSON decoder.
It preserves all surrounding bytes and refuses missing/duplicate target IDs.
Exercise HEAD/index/working JSON variants and prove unowned decoded values and
surrounding bytes unchanged before retrying the scoped commit.

The next transaction caught a non-UTF8 byte (0x97) in an existing shared
Markdown working file. It refused before any reference or real-index mutation;
the failed helper/private index remain preserved. Markdown handling now uses
lossless surrogate escape and retains each unowned line's exact terminator,
including mixed LF/CRLF. This changes only the four owned issue rows, owned work
log entry and appended preview policy; it does not recode another owner's text.
The commit regression must cover actual HEAD/index/working Markdown inputs too.
