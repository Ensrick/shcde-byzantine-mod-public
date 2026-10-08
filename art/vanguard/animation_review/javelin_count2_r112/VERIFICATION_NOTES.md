# Offline verification resource correction

The first local verification retained every keyframe and pose matrix as nested
Python tuples. It was stopped while still running: 190.89 CPU seconds and
10,042,068,992 bytes of working set in the last observation. There was no
verification pass, render receipt or author-facing media from that trial.
`verify_resource_trial.py` preserves that implementation. The saved two-javelin
scene and approved source were not changed.

The replacement hashes curve coordinates/handles and metadata incrementally,
and hashes all bone/mesh world matrices for each of the same 801 phases.
Blender matrix/keyframe values are represented with float32 buffers. No sample,
action, geometry/material comparison or expected visibility condition is removed.
Source and candidate are still independently reopened. Bounded progress records
report actual action/mesh/bone counts and sampled phases. These comparisons
establish preservation, not animation quality or game integration.

The compact trial inspected all632 archived actions and then correctly failed:
spare C was visible at frame1. Its401 inherited `hide_render=False` keys override
the builder's static flag. `static_visibility_trial_manifest.json` and the
bounded `static_visibility_trial_probe.json` freeze the failed saved scene and
six actual visibility samples. Its renders are diagnostic, not count2 media.

The corrected derivative copies only spare C's action and makes its visibility
keys True. All transform keys and the original source action remain. The final
check compares the source's active body/equipment actions, model/materials and
the same801 pose/visibility phases, plus the unchanged original action-name
inventory. It explicitly checks that the new spare action differs only in its
visibility channel. Unused archived donor-clip curve values are outside this
bounded verification; the approved source file remains frozen independently.
Count-kit builders must check actual post-frame-evaluation visibility, not just
the property immediately after assigning it.

The first action-copy trial passed the visible frame1 setup but lost the
now-unused original spare action on save/reopen. The original-action inventory
check rejected it. `orphan_action_trial_manifest.json` freezes that scene.
The final build marks the original spare action for retention before assigning
the copy. This changes an archival flag only; all original curve values and
the complete visible motion remain protected. Save/reopen is required before
declaring a kit derivative valid.
