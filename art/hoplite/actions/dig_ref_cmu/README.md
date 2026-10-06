# CMU digging reference (motion capture + session video)

Real human digging, used as body-coordination reference for the Hoplite dig (R20+).

| Trial | CMU description | Files (in `_source/`, git-ignored) |
|---|---|---|
| Subject 79, trial 04 | "digging" (actor everyday activities) | `79.asf`, `79_04.amc`, `79_04.mpg`, `79_04.avi` |
| Subject 80, trial 05 | "digging a hole" (assorted motions) | `80.asf`, `80_05.amc`, `80_05.mpg`, `80_05.avi` |

Source: CMU Graphics Lab Motion Capture Database, http://mocap.cs.cmu.edu/ (search: motion "dig").
Licence (CMU, as restated by redistributors): free to use and modify; may be included in commercially sold
products, but the data may not be resold directly, even converted; credit mocap.cs.cmu.edu.
SHA-256 of each downloaded file is printed by `sha256sum _source/*` and listed in the R20 notes.

Observed in the session video (front camera, 320x240, 29.97 fps; frames via `extract_video_frames.py`):
both actors mime digging WITHOUT a shovel. They bend forward at the hips with knees bent, the arms do most
of the reaching and lifting, and they throw over a shoulder. No real shaft, so grip and hand placement are
not evidence; use for body timing and lean only.
