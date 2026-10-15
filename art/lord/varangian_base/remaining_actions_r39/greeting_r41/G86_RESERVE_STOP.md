# G86: owned reserve stop during greeting verification

G86 remains **FAILED**. Its original retained-process monitor stopped only its
owned Blender child when available machine RAM reached **1.9175949097 GiB**,
below the unchanged **2 GiB** reserve. Native exit was 1 after **169.297 seconds**.
No animation violation was reported before that resource stop. No candidate or
source file was modified; no final `ACTOR.json` or `geometry/CAPTURE.json` exists.

The durable callback marker acknowledges **182** completed prefix replay rows,
with zero fresh physical callbacks and zero accumulated temporal failures.
The original G85 manifest proves **279** completed physical witnesses, so the
retry uses that stronger original manifest rather than G86's shorter replay.
Full verification and the requested preview remain pending.

Preservation record:
`D:/CodexArtWork/Lord_Greeting_R41/g86_reserve_failure_v1/PRESERVED.json`

SHA-256: `4812eb360d0e6de298ddfe23b7e215279259118a181e151c7d6484cbf0ce479b`.
It hashes 243 output/work/freeze files, retains closed logs/resource/freeze
copies, records no log change during collection, and confirms all 980 frozen
dependencies remain unchanged. The original failed records are retained.

The fresh retry freeze is
`D:/CodexArtWork/Lord_Greeting_R41/paired_stage2_resume_inputs_r2/FREEZE.json`,
SHA-256 `91cbe5e4a29da6a955206f0ea8b6d18afe25b2e23fbccfba5bf06e0554be071b`.
It preserves the exact model, motion, code, dependency map, and original G85
manifest (`f94b4b92e072bd15c6e73691a4626fb1a8a501694c740f55c1212170826fd5a8`).
Only its fresh output path and explicit retry provenance differ. The 5 GiB
launch floor, 2 GiB live reserve, CPU2 and original time bounds are unchanged.

At this record's creation, G87 is waiting in its startup resource gate; Blender
has not launched. The retry is **not complete**, and this record establishes no
animation acceptance, cloth result, author preview approval or game deployment.
