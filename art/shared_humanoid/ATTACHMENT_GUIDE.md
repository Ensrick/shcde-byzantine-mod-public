# Anatomical roles and prop attachments

Use this guide when adding a weapon, shield, carried object, or hand-held effect
to a unit built on the shared CC0 humanoid. The [anatomy map](../hoplite/shared_spearman/anatomy_map.json)
already names all 65 original bones and their parent chains. The role `right_hand`
resolves to the existing `hand_r` bone; its **head is the wrist**, not the center
of the fist. A prop must attach to a named grip frame, not to that joint head.

## Vocabulary an agent should use

| Name | Meaning | Use |
| --- | --- | --- |
| `right_shoulder`, `right_upper_arm`, `right_forearm`, `right_hand` | Existing source bones, via anatomy roles | Pose the limb; keep the original hierarchy and skin weights |
| `right_wrist_joint` | `hand_r` head | Anatomical landmark and keep-out reference; **never** a weapon grip |
| `right_palm_shaft_grip` | Bone-local center and orientation of a 33 mm upright shaft in the curled right hand | Body-side spear-like grip; isolated candidate, not yet approved |
| `spear_main_grip` | Prop-local centerline of the spear at the hand, 0.985 m above its butt | Prop-side mate for the body socket |
| `SOCKET.RightPalm.ShaftGrip` and `SOCKET.Spear.MainGrip` | Render-hidden, editor-visible Empty objects in the [candidate blend](candidates/attachment_socket_pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend) | Inspect positions and axes without reading coordinates |
| `LANDMARK.RightWrist.NOT_A_GRIP` | Render-hidden wrist Empty | Makes the joint-versus-grip distinction visible in the scene |

The character's left and right always mean **his** left and right. Rig roles
resolve through `semantic_rig.py`; tools should not infer body parts from object
positions or rename the 65 deform bones. All dimensions in an attachment
manifest are meters. A body frame is local to its **animated pose bone**. A prop
frame is local to the prop object. The manifest records each frame as XYZ
translation plus WXYZ quaternion. Axis arrows in the Blender Empty show its
orientation.

## One-call attachment

The tested [socket helper](../tools/attachment_sockets.py) aligns two named
frames. For the pilot's manifest and existing anatomy map:

```python
body_map = semantic_rig.load_anatomy_map()
frames = attachment_sockets.load_manifest("attachment_frames.json")
attachment_sockets.align_by_names(
    rig, spear, frames, body_map,
    "right_palm_shaft_grip", "spear_main_grip",
)
```

The helper bone-parents a newly imported prop to the named hand bone and
computes `body_socket_world × inverse(prop_grip_local)`. It rejects a prop
already parented to a different object or bone. The relationship then follows
animation. Do not
apply a constant world-space offset separately on every frame: that changes
the grasp as the arm moves. The pilot's [builder](candidates/attachment_socket_pilot/build_candidate.py)
shows this exact call and adds the three readable scene markers.

## How to add a different prop

1. Choose the anatomy role and existing hand pose. Start from a body grip socket
   only if the new object's handle fits the same hand shape and diameter. A
   different grip needs a newly calibrated body socket or hand pose.
2. Mark the new prop's actual contact frame in **prop-local** coordinates. Name
   it for its function, such as `sword_hilt_grip`, not `weapon_offset_2`.
3. Align the two frames with `align_by_names`; the helper also attaches an
   unparented prop to the correct bone. Keep the original rig, mesh and
   finger poses unchanged while testing the attachment.
4. Render the front, wrist side, finger side and top close-ups. Check shaft or
   handle placement on the **evaluated skinned mesh**, not just bone positions.
5. Reopen the saved candidate and test the grip at every keyed frame and
   half-frame of each action. Validate socket drift, wrist/forearm keep-out,
   **knuckle-row alignment** and per-finger intrusion with
   [`grip_quality.py`](../tools/grip_quality.py). Its initial limits are 10°
   for alignment and 2 mm maximum sampled overlap per finger. Then review
   game-size frames and all eight facings before calling the asset ready.

The first `right_palm_shaft_grip` is a **rejected visual candidate for this
33 mm spear**, not a universal hand socket. Its wrist clearance passes, but
the author observed excessive lower-finger intersection and a diagonal
knuckle row. The [strict grasp report](candidates/attachment_socket_pilot/grasp_quality.json)
quantifies both failures. The user's tolerance allows a little finger/haft
overlap, not a shaft through the fingers or wrist. The
[pilot README](candidates/attachment_socket_pilot/README.md) records the
geometry measurement and the remaining visual review. No shield-hand grip,
bow grip, sword draw, or new attack has been approved by this work.

The [aligned-knuckle candidate](candidates/grip_pose_search/README.md) corrects
this **at the standing pose** with a coupled shoulder/elbow/wrist solve and
small coordinated finger-bone opening. Its saved file passes the numeric grip
preflight and includes a new hand-local socket, but the idle, walk, thrust,
and sprite facings still need transfer and review. Never infer animation
approval from a one-frame geometry result. The [Claude handoff](CLAUDE_GRIP_HANDOFF.md)
sets out the remaining work.

Do not change `anatomy_map.json` merely to add sockets: the approved spearman
blend records its hash. Keep attachment frames in a separate manifest until
an approved migration deliberately rebuilds that saved baseline.
