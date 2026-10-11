# R32 selected geometry-only saved audit

The source capture recipe/dependencies remain frozen. Root dispatches this
separate `capture_candidate.py` only after selecting the native fit and writing
the two authorities. No `.blend` is saved by this audit. Output must be a new
external folder.

Arguments after Blender `--` are exactly:

```text
ABSOLUTE_OUTPUT_FOLDER ABSOLUTE_ROOT_PLAN.json ABSOLUTE_ROOT_PLAN_AUTHORITY.json
```

`PLAN.json` has exactly the following keys. Every selected native ID has one
prescribed value, including any selected boundary ID whose co remains original.
The source mapping is the captured stored `R30_original_source_vertex` value
minus one. A co-only plan uses `expected_weights: {}`. The anatomical receipt is
the externally pinned donor diagnosis/selection, not candidate-calculated co.

```json
{
  "source_sha256": "6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112",
  "baseline_receipt_sha256": "c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5",
  "objects": {
    "Lord_R30_Scale_lower_l": {
      "allowed_vertex_ids": [3],
      "allowed_fields": ["co"],
      "source_vertex_ids": {"3": 3209},
      "anatomical_selection_receipt": "ROOT SELECTED EXACT DIAGNOSIS/PLAN RECEIPT",
      "expected_co": {"3": [0.0, 0.0, 0.0]},
      "expected_weights": {}
    }
  }
}
```

The example ID/co is schema illustration, not an authorized fitting recipe.
Root must use the donor's exact selected nonempty bounded IDs and coordinates.

`PLAN_AUTHORITY.json` has exactly these keys:

```json
{
  "mode": "ELBOW_SOURCE_LBS_COORDINATE_WEIGHT_FIT",
  "source_sha256": "6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112",
  "baseline_receipt_sha256": "c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5",
  "plan_file_sha256": "SHA256 OF EXACT PLAN.json BYTES",
  "plan_digest_sha256": "elbow_guard.digest(parsed PLAN.json)",
  "candidate_path": "ABSOLUTE SELECTED SAVED NATIVE PATH",
  "candidate_sha256": "SHA256 OF SELECTED SAVED NATIVE BYTES",
  "capture_recipe_sha256": "SHA256 OF FROZEN capture_candidate.py BYTES",
  "dependencies": {
    "ABSOLUTE DEPENDENCY PATH": "SHA256"
  }
}
```

Dependencies must be exactly all nine path/hash rows from the frozen baseline
`receipt.json` plus `elbow_guard.py` and `modifier_metadata.py`. Use native
Python `str(Path(...))` paths to match the recipe on Windows; do not change old
dependency hashes. The recipe independently checks its own byte hash, the
baseline receipt and all five baseline files, source SHA, plan SHA/digest,
candidate SHA and dependencies before opening the source.

It first briefly opens the immutable R31 source at 240, validates its full
canonical signature/supplement/rest, and freezes deterministic writable modifier
RNA metadata plus an externally written supplementary receipt before candidate
open/comparison. Unsupported property/pointer serialization fails the capture.
Readonly computed scalar properties are excluded and explicitly named. ID
pointers are compared by RNA type/name/library identity; ID content authority
remains the separate canonical/supplemental captures.

It freshly opens the selected saved candidate and checks all16 raw snapshots,
declared exact coordinates/weights, global canonical signature, supplementary
key/image/layout data, rig head/tail/length/use_connect and modifier controls.
It deliberately changes the lower-left Armature vertex-group mask, requires
metadata rejection, and restores it before native capture.

The source/candidate native files never change. Hidden original-arm visibility
is temporarily enabled only for diagnostic evaluation and exactly restored.
All16 actual world arrays and palms/mace/chain matrices are captured at241 half
phases240..360, with original source/clavicle guards at every phase. Every
unchanged lower-shell ID, complete waist/hands/upper/supports/bracers and hidden
original diagnostic array is compared to the immutable source within1µm.
All matrices have the inherited1e-6 maximum absolute bound.

Persisted `candidate.json` and `motion.npz` use the baseline schema/index order
for independent join review. `audit.json` says PASS only after all preservation
checks. `receipt.json` pins all outputs, root authorities, supplementary source
receipt, source/candidate bytes and dependencies. Preservation does not establish
seam appearance, collision freedom, naturalness, all-action or author acceptance.
