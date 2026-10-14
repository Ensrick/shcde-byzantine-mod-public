# G80 assigned-pose startup refusal

G80 stopped after10.95s, native/caller1, before any PNG or scene save. Its original
five source files, stdout/stderr, refusal, native entry, spec/freeze and dispatcher
receipts were copied byte-exact before correction into the private
`assigned_probe_failure_g80_v1` evidence directory. `PRESERVED.json` SHA256:
`54b0470f29e3fdbbfa0cf2e06e8549c0f1bded37e8a49e1889d85ede071926b0`.
The old bank and source remain unchanged; nothing is installed in the game.

The actual traceback reaches `prepare_assigned_pose`'s ownership assertion:
`rig.animation_data and not rig.animation_data.nla_tracks`. This rejects two valid
source states: a static rig without animation data and a rig whose existing NLA
tracks are all muted. The generic original message does not identify which rig
was the first offender; this note does not invent that observation. The approved
source remains the exact dd831 model. A failed startup is not a geometry failure.

V2 changes only the source ownership policy and private output root. No animation
data is created. `None` remains a static rig. Existing animation data must contain
only muted NLA tracks; an active action is detached only when that data exists.
Every subsequent assigned pose must still have no active action and no unmuted
track. All original13 surface, triangle, joint/world matrix and3µm bounds remain
unchanged. Three other production files are byte-identical to the failed version.

The regression extracted and executed the actual old production AST gate and the
actual new `pose_action_owner` function with controlled animation-data objects.
Old static/muted cases reproduced RED. V2 accepted static, empty-NLA and all-muted
cases, and refused unmuted/mixed NLA before modifying an action. An undetached
action remains refused. Thirteen branch cases passed; fake RNA does not establish
real Blender dependency evaluation or visible geometry. The initial import-only
check missed this policy branch because it never inspected actual source rigs.
The new guard/frame/init AST comparison also confirms the geometry checks did not
change. The bounded receipt is in private `assigned_probe_code_audit_v2/RESULT.json`,
SHA256 `fb09cbe7c1ff97825b65781ab03ffb378081d6907755543570374f596be9b5ae`.

Self-review only: the correction and offline checks are complete. The separate
root-owned native run must still pass all actual geometry comparisons and produce
24 inspectable original PNGs. Contact classification, animation quality, cloak,
author acceptance and export remain pending. No original failed receipt is
rewritten, and no successful native result is inferred from these fixtures.
