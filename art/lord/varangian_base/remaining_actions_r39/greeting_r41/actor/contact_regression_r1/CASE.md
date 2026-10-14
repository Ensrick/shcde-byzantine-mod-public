# G79 greeting contact witness failure

Scope: offline geometry diagnosis and narrowly corrected point extraction. No
scene, model, animation, game file or historical receipt is changed here.

The current R40 actor completed all283 greeting fits, with zero source-fidelity
or temporal flags. Its565-phase keyed capture stopped at frame6.5/row13: mace
face9431 and genuine left-hand face1567 returned only one intersection point.
The unchanged physical grip gate correctly refused that incomplete witness.
No greeting candidate was saved. G79 source, freeze, logs and durable prefix
remain in `D:/CodexArtWork/Lord_Greeting_R41/actor_r1` and `actor_run_r1`.

Independent exact binary64 rational geometry proved that these triangles have
a positive noncoplanar72.788683nm intersection segment. The historical
`points()` helper merges coordinates less than100nm apart, erasing one end.
This is a witness-extraction defect; it does not justify a zero-length holding
exemption, a changed hand shape or wider grip bounds.

The first candidate, `contact_points_v2.py`, reduced merge distance globally.
Independent review rejected it before native use: strictly disjoint3cm
triangles2nm apart could yield two nearby false endpoints under the existing
inclusive barycentric tolerance. That candidate and its results are retained.

`contact_points_v3.py` retains original outputs whenever the original count is
not one. For a one-point result only, it uses `Fraction.from_float` on the18
observed coordinates. Degenerate/parallel/coplanar/point/disjoint cases retain
the original refused witness. A rescue requires strictly positive exact
plane-cut interval overlap and exact endpoint containment in both triangles.
The original .90 hand typing, shaft-face set,35mm cylinder, axial band and
greater-than1nm nondegenerate-segment rule remain unchanged. Exact fallback
work fails closed at10000 attempts,30s total or.5s per call; the final native
writer records aggregate cost in `POINT_EXTRACTION_READBACK.json`.

| Acceptance condition | Evidence/state |
| --- | --- |
| Actual G79 old witness fails first | `contact_regression_v3_actual/RESULT.json`, original1point/RED |
| Actual proper segment recovered | Same receipt, exact two-point witness; native scalar margins conservatively bound the complete segment |
| Zero/point/coplanar/disjoint/nonhand/nonshaft/outside-grip cases refuse |20 actual/negative cases PASS, receipt4867ab7bb6102a0bcf1540289930c4262ec574250a981f3ef864050127d05755 |
| Original1028 source classifier cases | Independent reviewer owns rerun; separate receipt required |
| Full565 current keyed phases, source preservation and saved reopening | Pending new root-owned native actor job |
| Visible arm/armor contacts, fresh cloth and complete views | Pending; these numeric tests do not assess visible penetration |
| Author approval, native timing or in-game installation | Not claimed |

The current regression uses exact production AST functions and actual durable
native triangles. Its offline reconstructed shaft calibration differs from the
native calibration by117nm, explicitly reported. It is not substituted for
native authority: a separate bound from the recorded native first-point radius
and axial values proves the new endpoint lies within the original margins.
No BVH, Blender, continuous intersection or closed-volume proof is claimed.
