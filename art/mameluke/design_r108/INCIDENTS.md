# R108 local tooling findings

Inventory attempt 1 failed before opening any native source: Blender background
Python does not put the script directory on sys.path. Exact log and pre-run helper
snapshot remain in the owned ignored log/input paths. Add the explicit local
path before importing helpers. Use the unique `bank` module name to avoid the
existing production `common` helper namespace. No model or source was changed.

Build 1 stopped before saving a candidate: scale/saber relaxed phase1 has12
metal cuff/whole-hand crossing pairs in the fixed original fitted-face selection,
plus162 lining pairs. Raw source and input snapshot/log remain unchanged. This
must be compared against actual approved scale attentive and transferred actions;
the earlier cropped local cuff probe is not the same face/whole-hand scope.
Do not drop intersecting faces or weaken the zero-metal gate to make it pass.

Read-only `contact_probe` reproduces12 broad metal pairs in the *approved attentive
source too*, not just the relaxed transfer. The whole4145-triangle glove object
also contains covered forearm surfaces beneath the bracer. The original R101
hand contract uses hand_r/digit weights>.65 (1692 triangles). `hand_scope_probe`
reidentifies that same fixed original face selection through the original Mask:
all attentive/relaxed/held look samples have zero exposed-hand metal contacts.
The broad counts12 (attentive/relaxed) and42 (held look) remain reported and OPEN;
they are not erased or labelled whole-assembly clearance. The narrowed semantic
hand check restores the original tested hand scope, with nonempty1692 triangles,
instead of changing geometry to satisfy an inappropriate all-glove zero gate.
All original cuff faces and full4145-triangle contacts remain in each receipt.

Build2 was intentionally stopped unsaved after relaxed and partial attentive
checks; exact owned worker identity/PID48532 was verified, other workers untouched.
Its source-native reads were slow, not an art failure. Adopt native measured bone
parents for lance/hip saber instead of redundant independent prop baking. All
complete source action curves remain exact outside the four old lance carry
controls. Verify73 evaluated phases per clip against the dense captured donor,
37 cuff/19 weapon observations and reopened73 phases. This tests source identity
and attachment directly rather than adding identical motion keys. Exact earlier
helper snapshots and logs remain available; no source or saved candidate changed.

Build3 verified and saved the complete five-action scale bank (SHA505ca42d…;
reopened basis/posed/world errors0). Later, after the first lamellar lance action,
Blender4.4 crashed in BKE_blendfile_link/bpy_lib_exit while appending attentive
actions from the same R103 file currently open. Exact native crash copied out of
Temp before restart: build_3_lamellar.crash.txt, SHA09f0f52e538b038d9c9068764768d43adbf9ece4b6261c893e034a9bd9d9780d.
No lamellar candidate was saved. Preserve the verified scale bank, start a fresh
lamellar-only process and copy existing actual Action datablocks when source and
appearance hashes match. Never call libraries.load against that same native.
The exact old branch and native failure remain frozen in run_inputs/build_3.
No runtime/game/desktop or original appearance change.

CPU loop batch1 was deliberately stopped to avoid a long redundant frame render;
owned worker PID9052/script loops.py was verified before stop. All generated CPU
frames/logs/input snapshot remain. A separate fresh OptiX probe renders the exact
same source/frame/camera/material/sampling configuration: native pose error0;
23,902 opaque pixels have mean absolute RGB delta0.0987/255,99th percentile1/255,
alpha delta0. Actual paired image inspected: no visible appearance loss. NVIDIA
RTX3080Ti had9GiB available and10% utilization before selection. Device preference
is process-local, never saved. New complete GPU frames go into loops_gpu, with
uniform backend per delivered loop. CPU8sample static proofs are retained.

GPU batch1's recorded frames are preserved and SHA-checked by the continuation.
Its exact owned worker PID42528 was stopped, with all raw inputs/logs retained.
The continuation groups both cameras per evaluated pose instead of evaluating
the same frame twice. Existing recorded PNGs are never overwritten; any image
interrupted before its progress receipt is retained as an unrecorded orphan.
Native scene SHA, camera, sampling, shaders, source clock and pose/request checks
stay identical. Composition sorts by native phase and requires the exact complete
regular frame sequence and encoded duration, independently of render order.

Shared evidence commit9646b66c completed its HEAD transaction but then encountered
another session's index.lock while reconciling the shared index. Do not delete
that lock or blindly rerun a record helper that already created the artifact.
Verify that HEAD retains the owned commit, then reconcile only the owned artifact
blob and exact WORK_LOG release row against current index/working versions after
the lock clears. Recovery used atomic index-info for those two entries and kept
all unrelated staged entries unchanged; the release is present in HEAD/index/
working and both board gates pass. See shared_record_recovery_receipt.json.
No native/media/game bytes changed; the already verified art archive remains exact.
