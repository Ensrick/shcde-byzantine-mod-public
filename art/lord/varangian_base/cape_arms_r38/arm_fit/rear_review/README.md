# Rear shoulder opening: bounded source/V2 comparison

Root flagged the dark slot in the cape-absent Arm V2 rear-quarter frame at
source240. [REAR_REVIEW.json](REAR_REVIEW.json) pins the current native hashes,
camera, actual source/candidate captures, image and read-only query.

The cited slot is inherited from R34. In the explicit pixel rectangle
`[232,210,249,252)` of the480×576 review, all714 rays hit exactly the same object
and world point before and after the four scoped coordinate fits. No ray in
that rectangle loses its surface. Hits include the original shoulder support,
body and inner torso seen through an unchanged armor-shell opening. Several
actual dark pixels have RGB near0.004 despite hitting real source surfaces.
This is predominantly shadowed inner geometry, not a newly missing arm.

The broader rectangle does change:28 source support-cloth rays become empty
at pixel bounds x263–272 / y209–221, on the outside/front shoulder silhouette.
That is where protruding cloth was fitted inward; it is outside the dark slot.
The full rear projection and every rear cloth coordinate are therefore **not**
claimed unchanged. The four supports have an explicit changed-coordinate list;
all source metal boundaries and protected surfaces remain held.

The query uses the nineteen recorded arm/torso surfaces and actual V2 cloth at
one explicitly mapped native phase, with the frozen orthographic media camera.
No new render, GPU work, native edit/save, physics or desktop interaction was
performed. This is a precise geometry comparison, not proof of identical pixel
shading, all-phase closure, complete contact clearance or author acceptance.
The older rear connection opening remains a model review boundary.

`check.py` runs in empty headless Blender4.4 to use its native BVH/camera math;
it opens only the frozen array/image receipts, not a model scene. Its initial
dispatch had a parse-only missing-space error before any execution. The source
was corrected, AST-preflighted, then the read-only query completed in6.15seconds.
No production recipe or model authority changed.
