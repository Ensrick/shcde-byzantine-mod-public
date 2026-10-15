# Bounded greeting verification

**Superseded validation route:** R44 and the original R43 full Stage2 share the
native-versus-JSON signature comparison defect documented in
[G88 signature failure](../G88_SIGNATURE_FAILURE.md). Use the reviewed
[R45 route](../actor_chunks_r45/README.md), which is currently running and has
not yet been accepted. Retain R44's commands and description below for historical
failure reproduction; they are not the recommended current launch path.

The saved G83 greeting actor is immutable. This route divides its verification
into six clean native jobs: owned global indices `0..99`, `100..199`,
`200..299`, `300..399`, `400..499` and `500..564`. Global frame is index / 2.
Each later job first evaluates the preceding index through the original full
callback, then retains its quaternion state for the first owned sample. There
are **565 unique phases and 570 actual evaluations**, including five contexts.

Each job uses the original source/hand/joint/constraint/feet/mace/contact and
temporal guards, the original frame-zero classifier calibration, complete
paired carry endpoints, and final whole-model/action signature equality. The
source, candidate and dependency hashes must remain unchanged. Each chunk
requires a clean original-handle resource receipt; failed-job witnesses are not
reused. The launch floor remains 5 GiB and the live reserve remains 2 GiB.

`prepare_chunks.py` binds the reviewed code and original G85 input authority
closure. `run_chunk.py` owns the unchanged process lifecycle. `build_chunk.py`
and `capture_chunk.py` adapt the original verification scripts using exact
source anchors. A chunk produces `CHUNK.json`, **not** a complete actor receipt.

After all six jobs close successfully, `aggregate.py` verifies their exact
candidate/source/helper identities and resource/output links. It compares all
five overlaps across actual surface vertices and triangle identities, four rig
world/pose/basis matrices, actions, mace, and original pose/contact/physical
witnesses. It streams one mesh bank at a time into the existing complete565
layout and reopens the packed bytes to compare every owned interval. No full
bank concatenation is used. Its required external `--recipe-sha256` pins the
reviewed assembler before execution and is retained in the final freeze.

The final `ACTOR.json` explicitly describes six clean native jobs and offline
assembly. It retains the actual G83 save/reopen lineage and does not invent one
full565 native writer or exit. Exact-contact fallback budgets reset per native
job; totals include six constructor calibrations and the duplicate contexts.
Cloth, multiview author approval, native game timing and deployment remain
separate subsequent gates.

Run the focused offline regressions with `offline_checks.py --out <fresh-dir>`.
They exercise production source adaptation, domains, local/global offsets,
packing and boundary refusals. Their stand-in native geometry/BVH APIs do not
prove real model contacts, resource stability or visual quality. Both assigned
independent reviewers also inspect the original callback and retained-handle
caller. A passing offline receipt is not a native or artistic acceptance.
