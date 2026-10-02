# Border Rider — underhand lance thrust, R41

**R41 rejected:** the author clarified "we need palm down". This palm-up
candidate is retained as history. Use the separate
[R42 traditional thrust review](../traditional_lance_r42/README.md) for the
current correction; neither candidate has been approved or installed.

Author requested a new underhand attack after reviewing the existing two
overhand thrusts. This is a separate single-action candidate. R40, the approved
rest pose and the reviewed shooting attachment remain preserved.

The lance is supported by the original cupped right fist, palm up, with the
elbow below the haft. A short wind-up and seated torso/shoulder turn lead into
the thrust, followed by a brief contact hold and a complete recovery. The
shield stays on the left forearm. Reins retain R40's saddle drape and never
target a hand. The bow is stowed. Horse, rider meshes, textures and finger
poses are unchanged.

Review before sprite export:

- [Game camera loop](border_rider_underhand_game_r41.gif)
- [Close three-quarter loop](border_rider_underhand_close_r41.gif)
- [Weapon-side loop, whole horse](border_rider_underhand_side_r41.gif)
- [Front loop](border_rider_underhand_front_r41.gif)
- [Three-camera key poses](underhand_keyframes_r41.jpg)
- [Close-up grip and arm, ready/wind-up/contact](grip_and_arm_r41.jpg)
- [Overhand/underhand comparison](overhand_underhand_r41.jpg)
- [All weapon-side phases](all_phases_side_r41.jpg)
- [Front and unobstructed arm proofs](front_and_unobstructed_arm_r41.jpg)

The action is 1.8 seconds, with 36 Cycles frames at 50 ms each. Pose/contact
checks sample 73 poses at 25 ms, including the repeated endpoint. This is a
chosen review duration, **not native carrier timing**: R40's native sequence
contains two strikes, whereas R41 contains one. Routing, damage-event timing,
entry from carry and all game facings must be addressed separately before
installation. Author review is pending. No game files were changed.

## Checks and limits

The manifest records all sampled lance contacts with actual horse, source body
(excluding the 12 cm grip region), and visible outfit triangles. These must be
zero. Original source hand geometry is checked, both sides' digit-local matrices
remain identity, and protected mesh/material fingerprints must stay unchanged.
Both upper-arm and forearm segment lengths must match the source within 4 μm.
Palm/socket coincidence must be within 3 μm, with exact body-pose endpoint
closure. Actual shield contacts and seat diagnostics are recorded as review
data; they are not automatically reclassified as acceptable contact.

Additional scoped gates keep the right elbow below the grip and outside the
shoulder, the original finger-curl normal facing upward, and the calibrated
wrist swing below 25°. These are useful checks for this particular action, not
a comprehensive human joint-limit system. Close-up images are required because
a low numerical wrist angle alone can still hide an elbow folded across the
chest. No continuous collision certification, full hand-surface clearance,
stowed-bow clearance or game implementation is claimed.

Final sampled measurements: maximum calibrated wrist swing 21.98°, minimum
finger-curl normal/up dot 0.923, elbow at least 12.16 cm below the palm center
and 1.93 cm outside the shoulder. All 73 sampled lance contacts are zero;
rein/horse contacts are also zero. Shield/forearm contacts remain recorded
from the retained forearm attachment and require visual review.

## Sources and method

Rebuild uses the same frozen R34/R28 assembly as R40. Human-authored source
horse, body, outfit and gear provenance remain in the existing manifests and
credits; no new assets were downloaded. Quaternius Standard animation inventory
does not include a mounted spear attack. This candidate adapts the existing
complete mounted-body solver recipe, not motion capture or a retargeted full
human attack clip.

Primary historical reference: mounted low lance guards in Fiore's Getty
manuscript, MS Ludwig XV 13, folio 41r, as transcribed/reproduced at
[Mounted Fencing](https://www.wiktenauer.com/wiki/Fiore_de%27i_Liberi/Mounted_Fencing).
This informs the low-guard idea only; it does not provide captured motion,
attack timing, or evidence of a specifically Byzantine technique. The local
probe evaluated visual grip and anatomy independently.

## Reproduce

Run from the repository root, using the project's bundled Python for packaging:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/underhand_lance_r41.py -ScriptArgs --arm-proof -Tag br_underhand_r41_arm
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/underhand_lance_r41.py -Tag br_underhand_r41_full
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/detail_underhand_r41.py -Tag br_underhand_r41_detail
python art/border_rider/candidates/shared_mount/compose_underhand_r41.py
```

Use `--solve-only` for the 73-pose arm diagnostics without rendering; `--probe`
renders six full-figure key poses. Temporary render frames and rejected probes
are excluded from version control. See [changes.md](changes.md) for the short
review summary and [PROCESS_NOTES.md](PROCESS_NOTES.md) for repeatable lessons.
