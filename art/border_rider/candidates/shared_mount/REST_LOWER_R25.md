# R25: lower the rest pose further

Author accepted this rest position and requested subtle idle movement/fidgeting.
[R26](REST_FIDGET_R26.md) uses this position as its neutral; animation approval
remains separate from this pose approval.

Author accepted R24's forearm/wrist relationship for continuation and asked to
increase the arm angle more and tilt the bow inward slightly more for rest.
Baseline: R24, commit `5969222`. Allowed changes: another 12 degrees of internal
elbow opening and a separate 6-degree inward wrist/held-bow tilt. Shoulder and
bicep stay fixed. The wrist and bow first follow the elbow rotation together;
there is no actor-space orientation compensation. The extra wrist adjustment
is explicitly bounded and only implements the separately requested inward tilt.

Protect the source standing fist and all digit local poses, arm lengths and
scale, bow/hand grip socket, other body bones, outfit/materials, equipment meshes,
horse, and absent reins. Render with the existing actual Cycles sprite lighting.
Keep all source scenes immutable and record SHA-256 in the receipt; do not save
the private assembled Warrior scene. Starting from an accepted detail does not
certify the full idle or other actions.

Implemented verification separates elbow-chain carry from the extra wrist tilt:
hand/forearm relative matrices must stay unchanged after elbow carry, then the
hand receives exactly 6 degrees about the named inward axis. The unchanged bow
socket carries the bow. Verify source fist shape, joint lengths/connections,
unrelated bones, protected meshes, and sampled equipment/body contacts across
the existing 32 idle samples. The metacarpal/forearm angle gate is a bounded
change guard, not a full anatomical limit test. Inspect front, true side and
three-quarter stills before further rest animation work.

Review pending. Existing bow-mount fitting, shooting/gaits and continuous-contact
tests remain pending. This changes the pose throughout the existing idle, not
the idle choreography. No sprite export, install, game launch or desktop control.

Reproduce headlessly with `art/varangian/gear/run_blender.ps1`, the uniform-scale
source and `rest_lower_r25.py`; label with `compose_rest_lower_r25.py`.
Outputs: `art/border_rider/review/rest_lower_r25/`.

Completed local evidence: first sample opens the elbow from 112.1 to 124.1
degrees and lowers the hand another 45.2 mm, to 76.2 mm below the elbow. The
metacarpal/forearm angle stays at 28.9 degrees during elbow carry, then becomes
33.4 degrees after the explicit 6-degree inward tilt. All 32 samples preserve
the source fist, bow grip socket and arm lengths/connections; sampled forearm
and non-grip equipment contacts remain zero. Matched front, side and
three-quarter Cycles views were inspected. The lower hand and increased inward
lean are visible; author review is pending and this is not an installed update.
