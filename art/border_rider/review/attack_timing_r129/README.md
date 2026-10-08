# Border Rider one-second spear attacks, R129

Author request: “Make them faster, this should take closer 1 second or less for an attack”.

The complete medium, high and low actions now last **1.00 second** from preparation
through delivery and recovery. Medium is 2.5 times faster than R127; high and low
are 3 times faster than R128. No pull-back or recovery poses are removed.

| Action | Original duration | New duration | Complete preview |
| --- | ---: | ---: | --- |
| Medium | 2.50 s | 1.00 s | [Video](medium_one_second_r129.mp4) |
| High | 3.00 s | 1.00 s | [Video](high_one_second_r129.mp4) |
| Low | 3.00 s | 1.00 s | [Video](low_one_second_r129.mp4) |

Each video shows side, quarter and game views and repeats the full action six
times. Every original native image is retained in order, without interpolation,
repainting or frame dropping. Playback rates are 75 fps (medium) and 90 fps
(high/low). The actual saved equipped Blender scenes use those rates too.

## Evidence and limits

`timing_receipt.json` records source/candidate hashes, exact action-curve and
mesh/material inventory comparisons after reopening, and six evaluated object
phases. `pose_audit.json` independently compares all evaluated armature pose
matrices and visible local mesh vertices at 19 equal frame phases: no changes.
`media_receipt.json` records full decoding of each six-second video and all
450/540 output frames. Complete-action image inspection is recorded separately;
this is not real-time playback or live game acceptance.

The existing fitted cape motion is uniformly retimed with the body. It is not
a new physics simulation at the faster speed. Previously disclosed cape/armor
crossings remain (medium 58, high 635, low 726 peak triangle pairs). The original
geometry, fist shapes, grips, shield and horse-mounted bow case are unchanged.
The source medium pose approval remains valid; new timing and high/low author
approval are pending. No atlas export, game installation or attack DPS changes.

## Reproduce locally

From the repository root, with the protected R127/R128 equipped scenes and native
PNG frames present:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/attack_timing_r129.py -Tag border_rider_attack_timing_r129
python art/border_rider/candidates/shared_mount/compose_attack_timing_r129.py
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/verify_attack_timing_r129.py -Tag border_rider_attack_timing_r129_pose_audit
```

Use the project's configured Python with Pillow and imageio-ffmpeg. Private raw
scenes stay in ignored `_work/`; only native end-product previews and receipts
are committed. Underlying motion provenance remains the R127 Quaternius UAL1
`Punch_Cross` CC0 adaptation, not mounted-combat mocap. Original sources and
older timing previews are preserved.
