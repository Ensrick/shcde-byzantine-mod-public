# Collar skin: diagnose ownership before adjusting geometry

This is an exercised Cataphract forward-thrust finding, not a general animation
quality certificate. Exact source and candidate hashes are in the receipts.

1. Ray-query the actual visible evaluated surface at the complaint. Here the
   protruding silver/leather part belongs to the full scale torso, not the gold
   cloak brooch or the cloak cache. The brooch follows spine_03 correctly.
2. Compare the original transfer's actual skin weights with the anatomy. R83's
   body-skin search discarded ineligible nearby influences then silently used
   pelvis when none remained. Some upper collar vertices consequently followed
   the hips. Nonzero normalized weights and an unchanged pose do not prove a
   sensible attachment. A future transfer must stop and resolve that region
   when no eligible anatomical weights exist; never default it to the hips.
3. Reproduce the distortion through the complete action. Here an actual upper
   edge grows42.58 times its entry length. Preserve the source, visible failure
   frames and native evaluated coordinates before changing anything.
4. Resolve complete faulty skin islands, including duplicate vertices at UV or
   mesh-piece seams. A height crop cut a different island halfway and caused a
   new strain boundary. That candidate is retained and rejected. The current
   source's complete upper islands contain27 vertices, all above1.993m in this
   mounted entry pose. Their intended attachment is the upper cuirass/chest.
5. Preserve the fitted entry shape when changing skin ownership. Solve each
   selected vertex through the new actual linear skin inverse. This source has
   one linear Armature modifier; do not assume that inverse applies to DQS,
   subdivision, live cloth or a different modifier stack.
6. Reopen the saved candidate. Check original hands/cuffs, unselected coordinates
   and weights, topology/UV/material indices, actions, rig rest, attachments and
   original cloth/plume hashes. Compare actual affected edges at every half
   frame and render the complete equipped action, including recovery, at more
   than one angle. A finite edge diagnostic is not continuous collision proof.

The new checks are implemented in region_probe.py and check.py on this actual
native source. Their RED baseline is the original bad skin. Source motion,
author approval, sprite timing and installed live acceptance remain separate.
Do not propagate a skin patch by raw vertex coordinates to another source with
different bindings; resolve that source's actual topology and anatomy first.
