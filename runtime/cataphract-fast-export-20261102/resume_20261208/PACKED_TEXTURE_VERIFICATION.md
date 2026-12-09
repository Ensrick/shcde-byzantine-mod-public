# Faster Cataphract texture verification

The previous closed 11-view film reported 183.08 seconds inside the worker.
Six full source checks accounted for 163.27 seconds. GPU sampling accounted
for 0.43 seconds. These spans are measured within that run. A separate
24-film full-phase trial recorded 9.17 seconds of GPU sampling. Improving
the small film's setup and source checks leaves substantial work per phase.

The saved phase 96 catalogue contains 59 packed textures and 1,522 graph
references to them. The original checks read and hash 1,789,054,546 bytes
across all references and root image records in a full pass. Only 81,282,742
bytes belong to distinct textures.

The revised [verification helper](../frozen_packed_payload.py) reads each
packed payload once per synchronous catalogue check. It rereads metadata at
every graph reference, checks that references still identify the same image
and packed payload, and clears the cache at the end of each check. Every
subsequent full check reads and hashes the payloads again. The render
settings, geometry, poses, physics, materials, palette inputs, packet codec
and established source comparison stay as originally configured.

An offline replay with the saved catalogue's exact reference counts and
payload sizes used synthetic bytes. It produced identical digests while
reducing that hashing and copying workload from 2.082 to 0.109 seconds.
This measures the replay of packed byte reads and hashing. Native Blender
verify time, resident memory and complete-bank throughput still need direct
measurements. All 156 focused tests passed from the actual checkout,
including the cold absolute worker import, shader graph and film tests,
and the native-log parser replay against its exact archived log.

The [scoped review](OPTIMIZED_ACTOR_FILM_RENDER_REVIEW.json) approves one
sealed phase 96 film after fresh resource checks. The [film comparison](../compare_actor_film.py)
validates the complete 11-view receipt, source settings, packet headers and
decoded fields, and compares HDR field hashes and canonical-check timings.
If a difference appears, keep both native receipts and classify it against
the existing renderer-repeat evidence before promotion.

Two earlier baseline retries entered canonical verification then stopped
when another renderer started. The first stop's conservative closure
marker was reconciled under a fresh full census and ownership lock. The
original stop and reconciliation records are under
`_work/cataphract-fast-export-20261102/root/actor_film_stage_20261209T203621Z`.
The second supervisor confirmed closure immediately. Neither run produced
a film or certified the phase 1 depth and team-color corrections.

Only one of 17 production action banks is complete. The existing game
installation still has the one-appearance test build. A complete full-variant
bank, actual-packet verification and silent installation verification remain
open.
