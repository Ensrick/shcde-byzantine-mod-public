# Spear-in-palm socket pilot

This is an **isolated candidate** made from the approved
`art/hoplite/shared_spearman/shared_spearman.blend`. It changes only the spear's
attachment frame and adds render-hidden scene markers. The body, hand/finger
mesh, rig, actions, armor, helmet, shield and approved blend remain unchanged.
The author rejected its visible grasp: the lower fingers still pass through
the shaft and the knuckles are tilted. Keep this file as a wrist-placement
baseline, **not** a finished hand grip.

The source spear was placed relative to `hand_r.head`, which is the wrist.
Its shaft center was only 35 mm along the hand's local palm direction. The
candidate places that center about 94 mm along the same direction, inside the
original curled fingers. The selected world-space displacement from the
approved standing pose was (+11, −61, −6) mm; `calibrate_frames.py` converts
it once into a persistent **hand-bone-local** socket in
[`attachment_frames.json`](attachment_frames.json). Runtime placement uses
the named socket, never that world-space displacement.

In the [front](review/palm_final_front.png), [wrist side](review/palm_final_wrist_side.png),
[finger side](review/palm_final_finger_side.png), and [top](review/palm_final_top.png)
standing close-ups, the shaft runs through the curled-finger area rather than
emerging from the wrist. The [old wrist-side view](review/source_wrist_side.png)
shows the original error. This candidate's finger/shaft overlap exceeds the
author's tolerance. The strict [`validate_grasp.py`](validate_grasp.py) reports
a 33.56° knuckle-to-shaft angle and sampled maximum intrusion of 8.29 mm for
the ring finger and 6.24 mm for the pinky (also deeper intrusion for the
index and middle). It deliberately exits with failure here. See
[`grasp_quality.json`](grasp_quality.json).

`validate_candidate.py` reopened the saved `.blend` and tested every keyed and
half-frame sample of the existing idle (121 samples), walk (65), and underarm
thrust (73). The conservative evaluated-mesh check includes any hand polygon
touching the proximal wrist region and samples the 16.5 mm-radius shaft every
2.5 mm through a 120 mm interval around the grip. The minimum shaft-to-wrist
surface gaps were **3.61 mm idle, 3.61 mm walk, 3.53 mm thrust**; negative
would mean penetration. The body and prop socket frames stayed aligned within
0.3 µm and 0.01°. This is a wrist-region test, not a claim that the entire
hand or other equipment is collision-free. See [`validation.json`](validation.json).
As a negative control, the same test measured the original wrist-based
placement at **−16.38 mm**. A fresh, unparented spear copy also passed the
one-call helper test: it was automatically bone-parented and stayed aligned
through the sampled walk frames.
The [idle](review/idle_f30_finger_side.png), [walk](review/walk_f16_finger_side.png),
and [thrust](review/thrust_f17_wrist_side.png) close-ups show the fit through
representative actions. The existing thrust itself remains a preliminary
animation and was **not** accepted or modified here.

The candidate `.blend` contains three self-explanatory Empties under
`ATTACHMENT FRAMES — candidate`:

- `SOCKET.RightPalm.ShaftGrip` — center and axes of the grip, parented to `hand_r`.
- `SOCKET.Spear.MainGrip` — matching frame on the prop.
- `LANDMARK.RightWrist.NOT_A_GRIP` — the joint head that caused the old error.

Agents should use the [shared attachment guide](../../ATTACHMENT_GUIDE.md)
and [`art/tools/attachment_sockets.py`](../../../tools/attachment_sockets.py)
for future props. The JSON is the source of truth for this candidate. Adding
a new prop should require a named prop-local grip frame and one helper call;
a different handle or hand pose still needs visual calibration and validation.

## Rebuild and verify with headless Blender 4.4

From the repository root:

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$source = 'art/hoplite/shared_spearman/shared_spearman.blend'
$pilot = 'art/shared_humanoid/candidates/attachment_socket_pilot'
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 $source --python "$pilot/calibrate_frames.py"
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 $source --python "$pilot/build_candidate.py"
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 "$pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend" --python "$pilot/validate_candidate.py"
# Expected to fail for this rejected grip; it writes grasp_quality.json first:
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 "$pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend" --python "$pilot/validate_grasp.py"
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 "$pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend" --python "$pilot/test_fresh_prop.py"
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 "$pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend" --python "$pilot/render_action_grip.py"
```

`sweep_grip.py` re-renders the original and five offset trials against the
approved blend without saving it. `inspect_hand.py` records the raw joint,
finger, mesh and shaft coordinates used in diagnosis. No desktop or game
launch is involved.
