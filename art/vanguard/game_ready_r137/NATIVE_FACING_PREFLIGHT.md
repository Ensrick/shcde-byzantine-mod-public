# Source-facing safeguard, before game writes

R136 digging rigid shield is explicitly world-keyed with no parent. Rotating
only the existing actor facing root can therefore rotate the body without that
shield. Imported coordinated shovel/dirt hierarchy also needs actual checking.
This was identified by reading the exact receiving preparation; no bad dig
sprites or game files were installed.

`facing.py` binds only verified unparented props to the existing facing root,
with inverse binding and original native basis/actions unchanged. Already bound
props are left alone; any unknown parent hierarchy refuses adaptation rather
than moving an arbitrary parent. The native audit compares body world matrices
and16 actual shield/shovel/grain matrices at15 source phases/eight facings against
the same rigid whole-character rotation. The source-facing discrepancy is the
RED control; the receiving result must pass before GPU export. This changes only
the export-session hierarchy; approved source bytes and body motion remain exact.

The first source-only audit was stopped after observing10.49GiB private memory
and77.77 CPU seconds on owned Blender PID48884. No intermediate native-facing
receipt or render was written. Its process identity/stop record and original
empty buffered log are preserved in the staging logs. No other process was
stopped and the source hashes/live quiet Units remained unchanged.

The old checker materialized Python tuples for every key in every scene action,
including unrelated source-library clips. That unbounded allocation is removed:
the corrected checker hashes actual receiving body/prop actions one native
channel at a time. Whole-scene memory attribution was not measured; do not claim
the tuple allocation was the only source of the observed footprint. The
preflight now shares the unchanged20GiB/three-stable-read reserve and checks2GiB
remaining reserve between pose samples. It has **not yet passed a native retry**.
Compile/source and pool/save checks do not substitute for that missing result.

The digging renderer refuses a missing/failed receipt or changed source/helper.
The serialized queue runs this preflight only after R135 exits0 and all108
receipts exist. A failure stops the queue; it cannot render or install through
the missing safeguard. Native action/pixel/collision/game acceptance remain
separate checks. Never weaken this gate to promote unfinished sprites.
