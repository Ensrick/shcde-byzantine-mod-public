# R65 — validate the direction of curvature

R64's constant string length and moving tips were insufficient: it rotated the
native recurved ears as rigid shapes, preserving the visible concave reversal.
The author required those regions to straighten and bend the other way at draw.
Do not describe the earlier numeric pass as approval of the physical appearance.

R65 adds a draw-dependent tangent-profile blend. Each source centerline segment
keeps its arc length, but its tangent progresses from the original brace shape
toward a monotonic drawn arc. Cross sections, actual string tip anchors and
belly-contact samples follow the same mapping. The existing fixed-length string
solve chooses curvature load, not a string stretch or a body/hand displacement.
Separate controls: unroll fraction sets removal of reverse curvature; scalar
curvature load fits the unchanged drawing-hand target and actual string length.

Two implemented checks address this complaint:

- At full-draw phases 20/21, sum positive/reverse tangent changes over the outer
  35% of each limb; require below .01 degree, and inspect the actual native mesh.
- Compare fixed-camera R64/R65 full-draw equipment silhouettes, then the complete
  32-phase body action including brace return. A smooth centerline alone does not
  prove all real mesh contours, contact, recoil or human motion correct.

The scalar load angle is no longer identical to maximum mesh rotation: unrolling
also removes source curvature. Report `bend_parameter_deg` separately from
`max_source_segment_rotation_deg`. Do not reuse R64's “extra limb rotation” label.

No new whole-body motion, dynamics simulation, finger edits, material redesign,
sprite export or game deployment is authorized by this equipment correction.
