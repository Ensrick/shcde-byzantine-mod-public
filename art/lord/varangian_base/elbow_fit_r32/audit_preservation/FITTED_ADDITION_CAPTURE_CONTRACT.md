# R32 selected radial source patches

This is separate from the preserved visually rejected exact-source addition.
The PLAN and authority retain the source-addition schemas, but the authority
mode is `TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY`. Root freezes its selected
native via `freeze_fitted_addition.py --receipt ABSOLUTE_DONOR_PATCH.json
--candidate-sha ROOT_SELECTED_SHA --out ABSOLUTE_NEW_AUTHORITY_FOLDER`.
No root files are written until root runs that utility. The capture arguments
remain `OUTPUT ADDITION_PLAN.json ADDITION_AUTHORITY.json` after `--`.

All existing R31 data and native geometry stay held exactly. Only the two new
patch coordinates follow the independently frozen `RADIAL_PROFILE.json` and
`radial_profile.py`. Source-native vertex/face/edge IDs, UVs, topology, named
weights/group order, existing material, source binding and DQS are unchanged.
The profile uses original raw co and frozen source rig-rest head_local arrays.
It selects upper if dot(q−E,normalize(W−E))<0, lower otherwise including ties;
projects to the chosen unclamped centerline and scales only the radial component
by0.72. Float64 arithmetic is cast to float32 exactly once. Skeleton lengths,
actual source local matrices and all original rig/action/control fields stay
held; no source binding normalization or implicit geometry transform is added.

The guard independently reproduces all617 prescribed coordinates from the
source, rather than trusting donor/candidate expected geometry. It checks raw
co and native co hash exactly. Float32 axial-projection roundoff is bounded
within1µm; every source rest head/tail/length and native chain matrix stays held.

Authority dependencies are exactly the baseline receipt's9rows plus
`elbow_guard.py`, `addition_guard.py`, `fitted_addition_guard.py`,
`modifier_metadata.py`, `radial_profile.py`, and `RADIAL_PROFILE.json` (15total).
The actual recipe is `capture_fitted_addition.py`; the checked root wrapper is
separately pinned by the dispatch receipt.

All18 native world arrays are persisted at241 half phases in baseline index
order with new left/right patches16/17. All original16, complete waist/hands,
palms/mace/chain and enabled hidden-original diagnostic compare to source with
no vertex exemption. New patches are checked for fixed count/index layout,
finite actual native geometry and all241 samples. Their motion is governed by
the exact saved source-derived static prescription, source skin, complete rig,
action, binding and full native modifier controls. Source-world equality for
these fitted patches is explicitly not claimed. Join/contact/appearance metrics
must consume their actual persisted arrays, and author acceptance stays pending.
