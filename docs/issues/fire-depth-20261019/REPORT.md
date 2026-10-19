# F-09: flame depth investigation

State: offline rendering boundary reached. No geometry or presenter correction
is admitted to production source; the installed game is unchanged.

The current compiled Draw method retains the earlier depth policy, predating
DDS: particles move away from the shooter but keep its sorting order plus one.
Actual game metadata places terrain rows 49 sorting units apart. This is an
ordering mismatch worth investigating, not proof that it causes the author's
reported tile-shaped cutout. The earlier
[visual investigation](../fire-visual-20261013/REPORT.md) remains historical.

A private pure geometry prototype clips explicitly supplied support triangles
into rows while interpolating display coordinates, UVs, color and alpha. Its
bounded constructed cases and independent source review pass. A numeric corner
failure was preserved and corrected without dropping small positive display
areas. Those checks do not establish real physical support, pixel coverage or
Unity blending. The prototype remains unused and private.

It must not be integrated as a per-frame allocating solution. One constructed
30-particle case produces 972 fragments; static size accounting estimates about
941 KB for growing list storage and final output alone, per emitter/call,
before other allocations. That is an illustrative cost estimate, not a measured
Unity allocation. A viable adapter needs reusable scratch and persistent owned
row buffers, with correct invalidation for transform, alpha, rotation and
lifecycle changes.

The smallest identified support-data seam is the existing immutable RenderStop
snapshot: the combat Burst already has X/Y/Height, but that snapshot omits them.
Actual public rotation, integer tile-mapping, height and Grid APIs provide a
mapping route. Raised display Y is insufficient to infer physical support.
Neither that mapping nor a flame sorting slot is qualified yet; the native
projectile slot of +15 does not establish a flame policy.

Further verification needs the effective sprite vertices/UVs, textures,
material/property block, final transform/alpha and row/elevation relationship
after native, extender and unit sprite callbacks have completed. Baseline
native material identity alone does not prove final material or blend order.
Actual rendering observations and the author's pixel verdict are still needed.
Game launches remain held while the author tests another game.

Private evidence is retained under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/fire-depth-audit/`.
`geometry-candidate-1/CANDIDATE_HANDOFF.json` is
`e3226e848491decf90e4b3837e31b2bdf0a0f2c8e8f9aa44fcd448b1cb03877b`;
the subsequent independent source review explicitly limits floating-point
claims to detected ambiguity and bounded checks.
`adapter-feasibility-1/NATIVE_SUPPORT_COST_FEASIBILITY.json` is
`8b311d76e637a31f6cb37b484b0ccf559771804f00eec8d3e249eb002fbff29d`.
No shader, socket, atlas, team color, combat range/damage, audio or native hook
was changed. F-09 stays open.
