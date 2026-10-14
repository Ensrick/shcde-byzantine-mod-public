# V8 overhead native matrix refusal, 2026-10-13

Owner: `lord_remaining_review_r38`. Root owns shared tracking and native grants.
This is an internal native diagnostic failure, not an author live-game report.

Contract: preserve protected ArmV2 geometry/material/weights/rest, original fists
and neutral wrists/native bounds; retain approved source whole-body motion and
location-only source-scaled mace slide. Observe all181 half-phases before keys.
Unclassified contacts or failed strict checks must not save/promote an actor.

Frozen V8 SHA: `6559e49451abb1f2c7759918d48c569eea730f211b4a6088d1fe0c7dac192b06`.
Frozen builder SHA: `624cb9d726f4f5bca339ccab36aa42a68fd5e7e502bd094132c58f9951538f80`.
Protected original source SHA:
`33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
All failed bytes/logs remain in
`D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/native_overhead_v8/`.

Observed: owned PID28112 exited1 after95.19s. Peak RSS1.43GiB; minimum observed
free memory6.95GiB. No memory/walltime termination. Original file hash remained
unchanged. No arm keys or candidate native were written. Full original source
material/weight/polygon/index/binding provenance was captured successfully.

Completed15 actual native half-phases0..7. Maximum recorded palm-plan position
error0.001560mm, actual two-hand closure0.001311mm/0.000168degrees. Original
native body/wrist/fist/limits passed these phases. Actual sampled weapon/body and
nonpalm hand violations were zero; source-like arm/body seams are unclassified.
At phase7.5, `Actual mace transform differs from location-only plan` rejected
the strict maximum matrix-element threshold4e-6. The actual violating matrix
was not recorded before the assertion. This is **not181-phase coverage**.

Facts: offline affine derivation matches the numeric guide; actual native FK
and body/mace binding are separate evidence. The source native calibration
already disclosed accumulated float32 leaf-matrix discrepancies. Hypothesis:
native floating-point FK/parent composition contributes this tiny matrix error.
Unknown: actual violating matrix/error/axis, complete181 physical residuals,
source/candidate contact locations/material/depth/visibility. No threshold or
bound may be raised based on the hypothesis.

Observability defect: the failing numeric check throws before recording that
phase's native matrices, and actual surface/matrix arrays are saved only after
all181 phases. Consequently15 checked phases have scalar/contact observations,
but their full posed arrays were lost at process exit. Existing syntax/offline
checks cannot reproduce actual native precision or reveal this missing output.

Next fresh observer: preserve frozen V7/V8 and all original acceptance criteria.
Record actual native matrices plus an independent actual-native parent/axial
affine equation before numeric guide comparison. Failed guide comparisons stay
failed and forbid keys/save, but collect complete181 observations when the
original raw anatomy/fist/wrist/constraint guards remain valid. Hard model or
anatomy failures remain immediate stops. Retain partial native arrays/matrices
on a stop; do not rely on final-only capture. The same numeric criteria must
reject deliberately corrupted guide matrices and remain rejected in receipts.
Only actual complete evidence can determine a justified correction.

Status: FAILED native diagnostic, preserved/source safe; no actor approval,
no cloth, no movie, no export or installation. Reviewer: self-review only.
