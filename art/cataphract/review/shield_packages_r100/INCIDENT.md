# R100 A: coordinate anchor assumption rejected

The first isolated package trial stopped after four libraries: a clean-boss
teardrop material uses R77_04_00 as its texture-coordinate anchor, not the
Cataphract_Shield object directly. The assertion stopped export before source
frames/material validation. Failed script/logs/partial libraries retained in
_work and _work/failed_a. No source scene or production file was written.
Root engineering/failure guides reread before the candidate repair.

Do not permit arbitrary object dependencies or drop procedural texture frames.
The next trial must prove each accepted native gear-coordinate reference has
the exact carrier world frame before mapping it to the isolated root, and
recheck that equality at every original half-frame phase. If unequal, stop and
preserve it as a separately framed coordinate node rather than assuming identity.
All sixteen library append checks must reject obsolete actor/rig dependencies.

## R100 B: transformed mesh corner normals changed

The fresh appended library failed the first normal comparison by0.0128264
vector units despite correct vertices/triangles/UVs. Mesh.transform on the
evaluated geometry changes its stored corner-normal result; this is not a
passed preservation gate. B's16 libraries, package receipts and failed verifier
remain in trial_b/failed_b. No source scene or production asset changed.

Candidate C keeps the evaluated mesh untouched in its original local frame and
stores the exact carrier-inverse × evaluated-object matrix on the part. This
avoids baking a coordinate change into mesh normals. Verify original corner
normals exactly against the untransformed evaluated source, plus actual
carrier-local geometry and nonidentity attachment. Root coordinate mappings
still require exact carrier-frame checks through all original native phases.
